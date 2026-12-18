"""Run from project root with PyMuPDF and Pillow."""
from pathlib import Path
import pymupdf as f
from PIL import Image,ImageOps
import html,io,re,base64
root=Path('docs/Y19')
out=Path('output/pdf')
out.mkdir(parents=True,exist_ok=True)
tmp=Path('tmp/pdfs')
tmp.mkdir(parents=True,exist_ok=True)
css="""body{font-family:sans-serif;color:#173149;font-size:11pt;line-height:1.35}
h2{font-size:14pt;color:#00776e;margin:13pt 0 4pt}
p{margin:6pt 0}table{border-collapse:collapse;width:100%;font-size:10.5pt}
td,th{padding:7pt;text-align:left;border-bottom:1px solid #d3e1e5}
th{background:#173149;color:white}td{background:#eff5f7}
.warn{background:#fff0da;color:#633707;padding:10pt;border-left:4pt solid #df9129;margin-top:14pt}
img{width:100%}h1{font-size:24pt;margin:0 0 10pt}"""
def render(name,label):
    doc=f.open()
    pages=re.split('^# ',(root/(name+'.md')).read_text(encoding='utf-8-sig'),flags=re.M)[1:]
    web=[]
    toc=[]
    for n,src in enumerate(pages,1):
        p=doc.new_page(width=595,height=842)
        lines=src.strip().splitlines()
        title=lines.pop(0)
        toc.append([1,title,n])
        body='<h1>'+title+'</h1>'
        while lines:
            line=html.escape(lines.pop(0))
            if line.startswith('@'):
                key=line[1:]
                path=Path('GUNCEL_Y19/kart_ust.png') if key=='ust' else next(Path('docs/user-guide/images').glob(key+'*.png'))
                im=Image.open(path).convert('RGBA')
                if key=='ust': im=im.crop(im.getbbox())
                buf=io.BytesIO()
                im.save(buf,format='PNG')
                body+='<img alt="'+title+'" src="data:image/png;base64,'+base64.b64encode(buf.getvalue()).decode()+'">'
            elif line.startswith('|'):
                body+='<table>'
                tag='th'
                while True:
                    body+='<tr>'+''.join('<'+tag+'>'+c+'</'+tag+'>' for c in line[1:].split('|'))+'</tr>'
                    if not lines or not lines[0].startswith('|'):break
                    line=html.escape(lines.pop(0))
                    tag='td'
                body+='</table>'
            elif line.startswith('## '):body+='<h2>'+line[3:]+'</h2>'
            elif line.startswith('&gt; '):body+='<p class="warn">'+line[5:]+'</p>'
            else:body+='<p>'+line+'</p>'
        head='EV40-PRO   /   Y19      •      '+label
        web.append('<section><b>'+head+'    /    '+str(n)+'</b>'+body+'</section>')
        p.draw_rect((0,0,595,48),color=None,fill=(.07,.17,.26))
        p.draw_rect((0,0,10,48),color=None,fill=(0,.74,.64))
        p.insert_htmlbox((35,15,560,43),'<b style="color:white;font-size:11pt">'+head+'</b>')
        space,scale=p.insert_htmlbox((35,66,560,790),body,css=css)
        print(name,n,round(space),round(scale,2))
        p.draw_line((35,799),(560,799),color=(.1,.56,.53))
        p.insert_text((36,819),'Y19    /    R02       +       17.12.2026       +       TEKNIK INCELEME',fontsize=9,color=(.24,.36,.45))
        p.insert_text((511,819),f'{n:02}  /  {len(pages):02}',fontsize=10)
    doc.set_toc(toc)
    doc.set_metadata({'title':'EV40-PRO Y19 | '+label})
    pdf=out/('EV40_Y19_'+name+'.pdf')
    doc.save(pdf,garbage=4,deflate=True)
    (root/(name+'.html')).write_text('<!doctype html><html lang="tr"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>'+label+'</title><style>'+css+'section{max-width:720px;margin:30px auto;padding:16px;break-after:page}section>b{color:#00776e}table{overflow-wrap:anywhere}</style>'+''.join(web)+'</html>',encoding='utf8')
    check=f.open(pdf)
    for i,page in enumerate(check):
        assert toc[i][1] in page.get_text(),page.get_text()[:90]
        pix=page.get_pixmap(matrix=f.Matrix(.33,.33))
        sheet.paste(Image.frombytes('RGB',(pix.width,pix.height),pix.samples),((i%4)*201,(i//4+offset)*282))
sheet=Image.new('RGB',(804,1128),'#aaa')
offset=0
render('kullanici','KULLANICI REHBERİ')
offset=2
render('donanim','TEKNİK SERVİS')
sheet.save(tmp/'check.png')
