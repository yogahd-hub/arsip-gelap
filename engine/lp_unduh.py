import sys
from huggingface_hub import snapshot_download
snapshot_download("KlingTeam/LivePortrait", local_dir=sys.argv[1] if len(sys.argv) > 1 else "pretrained_weights",
                  ignore_patterns=["*.git*", "README.md", "docs/*", "*animal*", "*xpose*", "insightface/*"])
