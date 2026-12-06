"""Upload the browser model files to Hugging Face (jpivarski/opus-mt-tc-big-en-fr-attention-onnx).

  HF_TOKEN=$(cat HUGGING-FACE-KEY.txt) python upload_hf.py ONNXDIR
"""
import os, sys

from huggingface_hub import HfApi

REPO = "jpivarski/opus-mt-tc-big-en-fr-attention-onnx"


def main():
    d = sys.argv[1]
    api = HfApi(token=os.environ["HF_TOKEN"])
    api.create_repo(REPO, repo_type="model", exist_ok=True)
    here = os.path.dirname(os.path.abspath(__file__))
    api.upload_file(path_or_fileobj=os.path.join(here, "hf-model-card.md"), path_in_repo="README.md", repo_id=REPO)
    for f in ("tokenizer.json", "encoder_int8.onnx", "decoder_int8.onnx"):
        print("uploading", f, flush=True)
        api.upload_file(path_or_fileobj=os.path.join(d, f), path_in_repo=f, repo_id=REPO)
    print("done:", [(f.path, f.size) for f in api.list_repo_tree(REPO)])


if __name__ == "__main__":
    main()
