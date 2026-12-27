import json,base64
o='// 由 Blender（env.py）匯出的精簡模型\n'
for n in('env',):
    o+=f'export const {n.upper()}={{meta:{open(n+".json").read()},data:"{base64.b64encode(open(n+".bin","rb").read()).decode()}"}};\n'
o+='export const LEAVES="data:image/webp;base64,'+base64.b64encode(open('leaves.webp','rb').read()).decode()+'";\n'
o+='export const ARCH="data:image/webp;base64,'+base64.b64encode(open('arch.webp','rb').read()).decode()+'";\n'
open('../assets/models.js','w').write(o); print(len(o))
