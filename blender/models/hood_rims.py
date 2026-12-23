"""I bordi colorati del cappuccio (`Hood/Rim0`…`Rim2` in `hooded_model.tscn`): il codice ne accende
uno per incappucciato. Girano attorno all'apertura di `hooded.py`.
Origine sull'osso `head`; lancio: blender -b -P blender/models/hood_rims.py
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import people as P  # noqa: E402
import pipeline  # noqa: E402

pipeline.empty_scene()
RIM = [(-0.190, 1.415, 0.247, 0.271), (-0.200, 1.415, 0.262, 0.286), (-0.222, 1.415, 0.264, 0.288), (-0.236, 1.415, 0.252, 0.276),
       (-0.236, 1.415, 0.236, 0.260), (-0.222, 1.415, 0.224, 0.248), (-0.190, 1.415, 0.222, 0.246)]
P.wearables("hood_rims", [("Rim%d" % i, [P.loft(RIM, mat, 28, angle=70)]) for i, mat in enumerate(("plastic_red", "plastic_cyan", "plastic_orange"))], "head")
