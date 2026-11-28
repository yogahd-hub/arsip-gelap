import logging, sys
sys.path.insert(0, ".")
logging.basicConfig(stream=sys.stdout, level=logging.INFO)
from image_to_annotations import image_to_annotations
image_to_annotations(sys.argv[1], sys.argv[2])
