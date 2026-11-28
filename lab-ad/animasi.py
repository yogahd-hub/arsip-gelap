import logging, sys
sys.path.insert(0, ".")
logging.basicConfig(stream=sys.stdout, level=logging.INFO)
from annotations_to_animation import annotations_to_animation
annotations_to_animation(sys.argv[1], sys.argv[2], sys.argv[3])
