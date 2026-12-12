from pypdf import PdfReader
r=PdfReader(r'C:\Users\samer\Desktop\DicesionDashboard\Livrable_Final\Rapport_Technique_DS2_Final.pdf')
print('pages=', len(r.pages))
alltext=[]
for p in r.pages:
    alltext.append(p.extract_text() or '')
t='\n'.join(alltext).lower()
for needle in ['Samer Rayen Ncib','CHAPITRE 1','CHAPITRE 2','CHAPITRE 3','Comparaison entre le diagramme de Gantt et le diagramme PERT','89 tests passés, 0 échec','Figure 1','Figure 10']:
    print(needle, '->', needle.lower() in t)
# check no duplicate "Figure 1 — Figure 1"
print('duplicate caption ->', 'figure 1 — figure 1' in t or 'figure 1 - figure 1' in t)
# page 1 text
print('---PAGE1---')
print((r.pages[0].extract_text() or '')[:500])
