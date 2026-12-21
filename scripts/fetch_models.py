"""Download a pinned OLMo-2 checkpoint, convert its torch pickles to safetensors, then build an MLX copy.

The upstream repositories ship weights only as pytorch_model*.bin. Each pickle is loaded once with
torch.load(weights_only=True), saved as safetensors, compared tensor by tensor, hashed and deleted.
Usage: fetch_models.py <repo_id> <revision> <out_name> [--q4]
"""
import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys

CACHE = "../../cache"
PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
META = ["config.json", "generation_config.json", "merges.txt", "special_tokens_map.json",
        "tokenizer.json", "tokenizer_config.json", "vocab.json"]


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while block := f.read(1 << 22):
            h.update(block)
    return h.hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("repo")
    ap.add_argument("revision")
    ap.add_argument("name")
    ap.add_argument("--q4", action="store_true", help="write a 4-bit MLX copy instead of bfloat16")
    ap.add_argument("--mlx-mirror", action="store_true", help="repository already holds MLX safetensors; download only")
    a = ap.parse_args()
    if a.mlx_mirror:
        return fetch_mirror(a)

    import torch
    from huggingface_hub import HfApi, hf_hub_download
    from safetensors.torch import load_file, save_file

    st_dir = os.path.join(CACHE, "models", f"{a.name}-st")
    tmp = os.path.join(CACHE, "models", f"{a.name}-pickle-tmp")
    os.makedirs(st_dir, exist_ok=True)
    os.makedirs(tmp, exist_ok=True)
    files = [s.rfilename for s in HfApi().model_info(a.repo, revision=a.revision).siblings]
    pickles = sorted(f for f in files if f.startswith("pytorch_model") and f.endswith(".bin"))
    record = {"repo": a.repo, "revision": a.revision, "source": f"https://huggingface.co/{a.repo}/tree/{a.revision}",
              "pickles": {}, "safetensors": {}, "meta": {}}
    for f in META:
        if f in files:
            p = hf_hub_download(a.repo, f, revision=a.revision, local_dir=st_dir)
            record["meta"][f] = sha256(p)
    weight_map = {}
    for i, f in enumerate(pickles):
        p = hf_hub_download(a.repo, f, revision=a.revision, local_dir=tmp)
        record["pickles"][f] = sha256(p)
        sd = torch.load(p, weights_only=True, map_location="cpu", mmap=True)
        out_name = f"model-{i + 1:05d}-of-{len(pickles):05d}.safetensors"
        out = os.path.join(st_dir, out_name)
        save_file({k: v.contiguous() for k, v in sd.items()}, out, metadata={"format": "pt"})
        back = load_file(out)
        for k, v in sd.items():
            w = back[k]
            if w.dtype != v.dtype or w.shape != v.shape or not torch.equal(w, v):
                sys.exit(f"tensor mismatch after conversion: {k}")
            weight_map[k] = out_name
        record["safetensors"][out_name] = {"sha256": sha256(out), "tensors": len(sd),
                                           "dtypes": sorted({str(v.dtype) for v in sd.values()})}
        del sd, back
        os.remove(p)
    with open(os.path.join(st_dir, "model.safetensors.index.json"), "w") as fh:
        json.dump({"metadata": {}, "weight_map": weight_map}, fh)
    shutil.rmtree(tmp, ignore_errors=True)

    mlx_dir = os.path.join(CACHE, "models", f"{a.name}-mlx-q4" if a.q4 else f"{a.name}-mlx-bf16")
    cmd = [sys.executable, "-m", "mlx_lm", "convert", "--hf-path", st_dir, "--mlx-path", mlx_dir]
    cmd += ["-q", "--q-bits", "4", "--q-group-size", "64"] if a.q4 else ["--dtype", "bfloat16"]
    subprocess.run(cmd, check=True)
    record["mlx_dir"] = os.path.relpath(mlx_dir, CACHE)
    record["mlx_convert_cmd"] = " ".join(cmd[1:])
    record["mlx_files"] = {f: sha256(os.path.join(mlx_dir, f)) for f in sorted(os.listdir(mlx_dir))
                           if f.endswith((".safetensors", ".json"))}
    shutil.rmtree(st_dir)
    record["intermediate_safetensors_deleted"] = True
    os.makedirs(os.path.join(PKG, "environment", "models"), exist_ok=True)
    with open(os.path.join(PKG, "environment", "models", f"{a.name}.json"), "w") as fh:
        json.dump(record, fh, indent=1)
    print(json.dumps({"name": a.name, "mlx_dir": record["mlx_dir"]}))


def fetch_mirror(a):
    from huggingface_hub import snapshot_download
    mlx_dir = os.path.join(CACHE, "models", f"{a.name}-mlx")
    snapshot_download(a.repo, revision=a.revision, local_dir=mlx_dir,
                      allow_patterns=["*.safetensors", "*.json", "tokenizer*"])
    record = {"repo": a.repo, "revision": a.revision, "source": f"https://huggingface.co/{a.repo}/tree/{a.revision}",
              "mlx_dir": os.path.relpath(mlx_dir, CACHE),
              "mlx_files": {f: sha256(os.path.join(mlx_dir, f)) for f in sorted(os.listdir(mlx_dir))
                            if f.endswith((".safetensors", ".json"))}}
    os.makedirs(os.path.join(PKG, "environment", "models"), exist_ok=True)
    with open(os.path.join(PKG, "environment", "models", f"{a.name}.json"), "w") as fh:
        json.dump(record, fh, indent=1)
    print(json.dumps({"name": a.name, "mlx_dir": record["mlx_dir"]}))


if __name__ == "__main__":
    main()
