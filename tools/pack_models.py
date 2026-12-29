"""Pack models/glb/*.glb into docs/models.js (the game loads them from there, also offline in the APK).
Rebuild the models first (needs Blender's Python module, run on a computer you choose, never the XP laptop):
    python3 models/make_models.py models/out
    npx @gltf-transform/cli weld   models/out/NAME.glb /tmp/NAME.glb
    npx @gltf-transform/cli quantize /tmp/NAME.glb models/glb/NAME.glb
Then:  python3 tools/pack_models.py
"""
import base64, os
here = os.path.dirname(os.path.abspath(__file__)); root = os.path.dirname(here)
d = os.path.join(root, 'models', 'glb')
names = sorted(f[:-4] for f in os.listdir(d) if f.endswith('.glb'))
js = 'window.KK_MODELS={' + ','.join(f'"{n}":"' + base64.b64encode(open(os.path.join(d, n + '.glb'), 'rb').read()).decode() + '"' for n in names) + '};\n'
open(os.path.join(root, 'docs', 'models.js'), 'w').write(js)
print(len(names), 'models packed,', len(js) // 1024, 'KB')
