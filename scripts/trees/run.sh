#!/bin/bash
# after the gate opens: python3 dl574b.py (run again until "all done"), then this. Rebuilds wt/trees/trees.b64.txt from the canopy polygons
set -e; cd "$(dirname "$0")"; PY=../../v/bin/python; [ -f 574.json ] || { echo "no 574.json yet"; exit 1; }
$PY a_seeds.py; $PY a2_match.py; $PY b_features.py; $PY c_model.py; $PY d_final.py
