"""Buat semua-layar.html: tiap keadaan panel berjajar, dengan Premiere + Node tiruan. Buka di browser untuk melihat tampilan."""
import html,re,os
D=os.path.dirname(os.path.abspath(__file__)); o=open(D+'/semua-layar.html').read(); src=html.unescape(re.search(r'srcdoc="(.*?)"></iframe>',o,re.S)[1])
stub=src[src.index('<script>\n// Premiere'):src.index('</script>',src.index('function CSInterface'))+9]; stub=re.sub(r"var MODE='\w+'","var MODE='__M__'",stub)
h=open(D+'/../extension/client/panel.html').read(); js=open(D+'/../extension/client/panel.js').read().replace('</','<\\/').replace('localStorage',"({getItem:function(){return 'asli'},setItem:function(){}})")
h=h.replace('<script src="CSInterface.js"></script>',stub).replace('<script src="panel.js"></script>','<script>'+js+'</script>')
o='<!doctype html><meta charset=utf-8><body style="margin:0;background:#555;display:grid;grid-template-columns:repeat(3,320px);gap:8px">'
for m in ('siap','jalan','beres','ragu','salah','pasang'):
    x=h.replace('__M__',m)
    if m=='pasang': x=x.replace('</html>',"<script>document.getElementById('taruh').click()</script></html>")
    o+='<iframe style="width:320px;height:410px;border:0" srcdoc="%s"></iframe>'%html.escape(x,quote=True)
open(D+'/semua-layar.html','w').write(o)
