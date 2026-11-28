from huggingface_hub import snapshot_download
snapshot_download("KlingTeam/LivePortrait", local_dir="pretrained_weights",
                  ignore_patterns=["*.git*", "README.md", "docs/*"])
print("model terunduh")
