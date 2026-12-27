# -*- coding: utf-8 -*-
"""MIS CMAHub | Python 3.9 ou superior | sem instalações adicionais.

Windows:
    py MIS_CMAHub.py
    py MIS_CMAHub.py --aprovar
    py MIS_CMAHub.py --base "C:\\Dados\\CMAHub.csv"

O painel abre no navegador. Encerre pelo terminal com Ctrl+C.
O servidor é local. Não compartilhe o script: contém a base industrial.
Importar CSV na interface mantém a prévia no navegador. Para substituir
a base de inicialização, configure ARQUIVO_CSV ou use --base.
Aprovação: cole o código MIS3- do pedido, confira o remetente e o recorte
e anexe o CSV gerado à resposta no Gmail. Não há envio automático.
"""

import argparse
import base64
import json
import webbrowser
import zlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

# CONFIGURAÇÕES EDITÁVEIS
TITULO = "Indicadores de manutenção"
EMAIL = "cesarnetto21@gmail.com"
HORAS_TOTAIS = None  # horas planejadas para o período integral
ARQUIVO_CSV = None   # None usa a base incorporada. Exemplo: r"C:\Dados\CMAHub.csv"
PORTA = 8765


def carregar_base(caminho=None):
    """Preserva a codificação original, inclusive Windows-1252."""
    if not caminho:
        return zlib.decompress(base64.b64decode(BASE))
    arquivo = Path(caminho).expanduser()
    if not arquivo.is_absolute():
        arquivo = Path(__file__).resolve().parent / arquivo
    return arquivo.read_bytes()


def recursos(dados):
    config = dict(titulo=TITULO, email=EMAIL, horasTotais=HORAS_TOTAIS,
                  arquivo="./dados/CMAHub.csv")
    return {
        "/": ("text/html", PAGINA.encode()),
        "/aprovar": ("text/html", APROVACAO.encode()),
        "/styles.css": ("text/css", ESTILO.encode()),
        "/app.js": ("text/javascript", PAINEL.encode()),
        "/config.js": ("text/javascript", ("const CONFIG = " + json.dumps(config)).encode()),
        "/dados/CMAHub.csv": ("application/octet-stream", dados),
    }


class Painel(BaseHTTPRequestHandler):
    """Serve apenas os componentes em memória, sem acesso ao disco pela URL."""

    def do_GET(self):
        if self.headers.get("Host") != f"127.0.0.1:{self.server.server_port}":
            self.send_error(403)
            return
        item = self.server.paginas.get(urlsplit(self.path).path)
        if not item:
            self.send_error(404)
            return
        tipo, corpo = item
        self.send_response(200)
        self.send_header("Content-Type", tipo + ("; charset=utf-8" if tipo.startswith("text/") else ""))
        self.send_header("Content-Length", str(len(corpo)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("Cross-Origin-Resource-Policy", "same-origin")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Referrer-Policy", "no-referrer")
        self.end_headers()
        self.wfile.write(corpo)

    def log_message(self, *args):
        pass


def main():
    parser = argparse.ArgumentParser(description="MIS | Painel local de manutenção")
    parser.add_argument("--base", default=ARQUIVO_CSV, help="CSV alternativo")
    parser.add_argument("--aprovar", action="store_true", help="Abrir a página de aprovação")
    parser.add_argument("--sem-navegador", action="store_true")
    parser.add_argument("--porta", type=int, default=PORTA)
    args = parser.parse_args()
    try:
        paginas = recursos(carregar_base(args.base))
    except OSError as erro:
        parser.error(str(erro))
    try:
        servidor = ThreadingHTTPServer(("127.0.0.1", args.porta), Painel)
    except OSError:
        servidor = ThreadingHTTPServer(("127.0.0.1", 0), Painel)
    with servidor:
        servidor.paginas = paginas
        url = f"http://127.0.0.1:{servidor.server_port}/"
        print("Painel:", url, "\nAprovação:", url+"aprovar", "\nCtrl+C para encerrar.", flush=True)
        if not args.sem_navegador:
            webbrowser.open(url + ("aprovar" if args.aprovar else ""))
        try:
            servidor.serve_forever()
        except KeyboardInterrupt:
            pass


# Interface original do MIS, incorporada para preservar o layout e a interação.


PAGINA = r'''<!doctype html>
<html lang=pt-BR>
<meta charset=utf-8>
<meta name=viewport content="width=device-width,initial-scale=1">
<title>MIS | Manutenção</title>
<link rel="stylesheet" href="styles.css">
<header>
<nav>
<svg width="36" height="36" viewBox="0 0 36 36">
<rect width="36" height="36" rx="9" fill="#39dfcb"/>
<path d="M4 19H11L15 9L21 27L25 17H32" fill="none" stroke="#09212b" stroke-width="3"/>
</svg>
<strong>MIS</strong>
<small style="margin-right:3%">Maintenance Intelligence System</small>
<button id="dash" onclick="page(0)">Visão geral</button>
<button id="log" onclick="page(1)">Quebras</button>
<span class=push id=badge>
</span>
<select hidden id=mode onchange="start()">
<option value=shared>Base compartilhada</option>
<option value=demo>Demonstração</option>
<option value=file>Base CSV</option>
</select>
</nav>
</header>
<main>
<div class="row title">
<div>
<h1 id=heading>
</h1>

</div>
<div class=actions>
<button hidden id="pedido" class="primary" onclick="solicitar()">Solicitar exportação CSV</button>
<button hidden id=importBtn class=primary onclick="pick()">⇧　Importar CSV</button>
</div>
</div>
<article class=filters id=filters>
</article>
<div role="alert" id="aviso" hidden></div><div id=panel>
</div>
<article style="padding:0;overflow:hidden">
<div class=row style="padding:18px">
<h2 id=recent>
</h2>
<button class=link id=more onclick="page(1)">Ver todas →</button>
</div>
<div style="overflow:auto" id=grid>
</div>
</article>
</main>
<input hidden type=file id=upload accept=".csv,text/csv" onchange="readFile(this.files[0])">
<dialog id=modal>
</dialog>
<script src="config.js?v=3">
</script>
<script src="app.js?v=3">
</script>
</html>
'''


ESTILO = r'''
*{box-sizing:border-box}
body{margin:0;background:#0b1018;color:#eff4fc;font:14px Arial,sans-serif;--a:#39dfcb;--b:#263141}
header,article,dialog{background:#131b27;border:1px solid var(--b)}
header{border-width:0 0 1px}
main,nav{width:93%;max-width:1440px;margin:auto}
nav,.row,.actions{display:flex;align-items:center;gap:12px;flex-wrap:wrap}
nav{min-height:72px}
strong{font-size:23px;letter-spacing:1px}
small,label,th,.muted{color:#9facbf;font-size:13px;font-weight:400}
button,input,select,textarea{font:inherit;color:inherit;border:1px solid #324055;background:#161f2e;border-radius:8px;padding:11px 14px;color-scheme:dark;max-width:100%}
button,select,tr[onclick]{cursor:pointer}
button:hover,tr[onclick]:hover{background:#233347}
.active,.link{color:var(--a)}
nav button,.link{background:none;border:0}
nav button{height:70px;border-radius:0}
.active{border-bottom:2px solid}
.primary{background:var(--a);color:#07201e;font-weight:bold;border:0}
.primary:hover{background:#76efde}
.push{margin-left:auto}
h1{font-size:28px;margin:0 0 7px}
h2{font-size:16px;margin:0}
.row{justify-content:space-between}
.title{margin:30px 0 22px}
article,dialog{border-radius:13px;padding:20px}
section{display:grid;gap:16px;margin:16px 0;grid-template-columns:repeat(5,1fr)}
.graphs{grid-template-columns:1.65fr 1fr}
.filters{display:flex;gap:12px;flex-wrap:wrap;align-items:end;padding:16px}
label{display:grid;gap:7px;flex:1;min-width:120px}
input,select,textarea{width:100%;font-size:14px;color:#eef4ff}
b{font-size:29px;display:block;margin-top:15px}
i{font-style:normal;font-size:16px;color:#a7b6ca}
svg{vertical-align:middle}
article svg{color:var(--a)}
.plot{width:100%;display:block;margin-top:18px}
table{width:100%;border-collapse:collapse;text-align:left;white-space:nowrap}
td,th{padding:15px;border-top:1px solid var(--b)}
th{background:#101721}
td{font-size:13px}
.pill{font-size:12px;color:#54e3be;background:#103633;border-radius:25px;padding:5px 10px}
.open{background:#392c21;color:#ffba71}
dialog{color:white;width:560px}
dialog::backdrop{background:#03070dbc}
form section{grid-template-columns:1fr 1fr}
.wide{grid-column:1/-1}
.bar{height:9px;border-radius:5px;background:#263244;margin-top:8px}
.bar div{background:#39d3c1;height:100%;border-radius:5px}
main{padding-bottom:40px}
#mode{width:auto;color:#ffc480;background:#30261e;border-color:#594129}
article{min-width:0}
@media(max-width:950px){section{grid-template-columns:repeat(2,1fr)}
.graphs{grid-template-columns:1fr}
nav button{height:44px;padding:6px}
nav{padding:10px 0}
nav small{display:none}
article{padding:13px}
b{font-size:23px}
.filters label{min-width:42%}
}


[hidden]{display:none!important}
#aviso{padding:12px;color:#ffc480}
#pedido:disabled{opacity:.5;cursor:default}
#grid{max-height:65vh}
th{position:sticky;top:0}
dialog p{line-height:1.5}
'''


PAINEL = r'''const $=id=>document.getElementById(id),esc=x=>String(x??'').replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('"','&quot;'),fmt=x=>x.toLocaleString('pt-BR',{maximumFractionDigits:2}),date=(n=0)=>{let d=new Date();d.setDate(d.getDate()-n);return new Date(+d-d.getTimezoneOffset()*60000).toISOString().slice(0,16)},day=n=>date(n).slice(0,10),br=d=>d.split('-').reverse().join('/'),types=['Mecânica','Elétrica','Automação','Pneumática','Hidráulica','Outros'],turns=['1º turno','2º turno','3º turno'],states=['Em aberto','Concluída'],names=['Prensa 01','Esteira 02','Injetora 03','Compressor 01','Robô 02'],titles=['Desgaste do rolamento','Falha no inversor','Sensor sem sinal','Vazamento de ar','Baixa pressão hidráulica']
let data,rows,key,tab=0,hours,from,to,base
function seed(){return [0,1,1,2,3,4,4,4,5,6,7,7,8,9,10,10,10,10,11,12,13,13,14,15,16,16,17,18,19,19,19,20,21,22,23,23,24,25,26,27,27,28,29].map((n,i)=>{let m=[0,1,2,0,3,1,0,4,2,0,1][i%11];return {id:i+1,d:day(n),e:names[m],t:turns[i%3],c:types[i%5],f:titles[i%5],s:i%17?states[1]:states[0],p:15+(i*17)%49+(4-m)*9,r:i%17?['Troca do rolamento','Revisão do acionamento','Ajuste do sensor','Troca da conexão','Revisão da bomba'][i%5]:''}})}
// A base compartilhada sempre vem do mesmo diretório do site.
const local = ['localhost','127.0.0.1','[::1]'].includes(location.hostname) || location.protocol==='file:'
let shared = [], firstDate, lastDate, warning=''
function start(){
 if(mode.value==='shared'){
   data=shared
   key='shared'
   reset()
   page(tab)
   return
 }
 key='misCSV1'+mode.value;data=mode.value==='demo'?seed().map((x,i)=>({...x,w:'W'+Math.ceil((Date.parse(x.d)-Date.parse(x.d.slice(0,4)+'-01-01')+86400000)/604800000),o:String(10+i%4*10),s:states[1]})):JSON.parse(localStorage.getItem(key)||'[]');reset();page(tab)}
function options(a,v){return a.map(x=>'<option '+(x===v?'selected':'')+'>'+esc(x)+'</option>').join('')}
function reset(){
let dates=data.map(x=>x.d).sort(); firstDate=dates[0]; lastDate=dates.at(-1)
filters.innerHTML='<label>De<input type=date id=begin value="'+(dates[0]||day(29))+'"></label><label>Até<input type=date id=end value="'+(dates.at(-1)||day(0))+'"></label>'+['Semana','Máquina','Operação','Turno','Categoria','Time atuando'].map((l,i)=>'<label>'+l+'<select id="'+['weekF','eq','opF','shift','cat','teamF'][i]+'"><option value="">'+(i===3?'Todos':'Todas')+'</option>'+options([...new Set(data.map(x=>x['weotcu'[i]]).filter(Boolean))].sort((a,b)=>a.localeCompare(b,'pt',{numeric:true})))+'</select></label>').join('')+'<button class=link onclick="reset()">Limpar filtros</button>'
filters.onchange=render;render()}
function page(v){tab=v;dash.className=v?'':'active';log.className=v?'active':'';heading.textContent=v?'Histórico de quebras':CONFIG.titulo;document.title='MIS | '+heading.textContent;pedido.hidden=!v;aviso.hidden=mode.value!=='shared'||!warning;aviso.textContent=warning;render()}
// Recorte por data inicial, equipamento, turno, semana e operação.
function render(){

from=begin.value;to=end.value;begin.max=to;end.min=from
base=data.filter(x=>x.d>=from&&x.d<=to&&(!eq.value||x.e===eq.value)&&(!shift.value||x.t===shift.value)&&(!weekF.value||x.w===weekF.value)&&(!opF.value||x.o===opF.value))
rows=base.filter(x=>(!cat.value||x.c===cat.value)&&(!teamF.value||x.u===teamF.value)).sort((a,b)=>b.d.localeCompare(a.d)||(b.h||"").localeCompare(a.h||"")||b.id-a.id)
pedido.disabled=!rows.length;let sum=a=>a.reduce((s,x)=>s+x.p,0),total=sum(rows),closed=rows.filter(x=>x.s===states[1]),days=1+Math.round((Date.parse(to)-Date.parse(from))/86400000),group=Math.max(1,Math.ceil(days/30)),bins=Array.from({length:Math.max(0,Math.ceil(days/group)||0)},(_,i)=>0)
rows.forEach(x=>bins[Math.floor((Date.parse(x.d)-Date.parse(from))/86400000/group)]++)
let max=Math.max(4,...bins),points=bins.map((v,i)=>[32+i*602/Math.max(1,bins.length-1),176-v*156/max]),path=points.map(p=>p.join(',')).join(' '),rank=[...new Set(rows.map(x=>x.e))].map(e=>[e,sum(rows.filter(x=>x.e===e))]).sort((a,b)=>b[1]-a[1]).slice(0,5)
hours=JSON.stringify([key,from,to,eq.value,shift.value,weekF.value,opF.value]);const full=from===firstDate && to===lastDate && !eq.value && !shift.value && !weekF.value && !opF.value
let h=mode.value==='shared'?(full?Number(CONFIG.horasTotais):0):Number(localStorage.getItem(hours)??(mode.value==='demo'?days*(eq.value?1:5)*(shift.value?8:24):0)),up=h-sum(base)/60,valid=h>0&&up>=0
let icons=['M4 20L12 4L21 20Z M12 10V14 M12 16V18','M12 7V12L16 14 M12 2A10 10 0 1 0 12.01 2','M9 2H15M12 2V5M12 9V14L15 15M12 5A8 8 0 1 0 12.01 5','M2 12H7L10 5L14 19L17 12H22','M3 16A9 9 0 1 1 21 16 M12 15L17 9M5 20H19']
panel.innerHTML=tab?'':'<section>'+['Quebras','Tempo de parada','MTTR','MTBF','Disponibilidade'].map((t,i)=>'<article><div class=row><span class=muted>'+t+'</span><svg width=21 height=21 viewBox="0 0 24 24" fill=none stroke="'+['#ffae69','#79afff','#bf9aff','#3adcca','#3adcca'][i]+'" stroke-width="1.8" stroke-linejoin="round"><path d="'+icons[i]+'"/></svg></div><b>'+[rows.length,fmt(total)+' <i>min</i>',closed.length?fmt(sum(closed)/closed.length)+' <i>min</i>':'—',valid&&base.length?fmt(up/base.length)+' <i>h</i>':'—',valid?fmt(up/h*100)+'<i> %</i>':'—'][i]+'</b></article>').join('')+'</section><div class=row><small>MTTR considera paradas concluídas. MTBF e disponibilidade usam todas as categorias e times.</small>'+(mode.value==='shared'?'<small>Horas planejadas · '+(valid?fmt(h)+' h':'sem base para este recorte')+'</small>':'<button class=link onclick="plan()">Horas planejadas · '+(h?fmt(h)+' h':'Definir')+' ✎</button>')+'</div>'+
'<section class=graphs><article><div class=row><h2>Evolução de quebras</h2><small>Por '+(group===1?'dia':group+' dias')+'</small></div>'+
'<svg class=plot viewBox="0 0 650 210"><defs><linearGradient id=g x2="0" y2="1"><stop stop-color="#2be3c6" stop-opacity=".34"/><stop offset="1" stop-color="#2be3c6" stop-opacity=".01"/></linearGradient></defs>'+Array.from({length:5},(_,i)=>'<path d="M32 '+(176-i*39)+'h602" stroke="#293444" stroke-dasharray="4 4"/><text x="4" y="'+(180-i*39)+'" fill="#99aabd">'+fmt(max*i/4)+'</text>').join('')+(points.length?'<polygon points="32,176 '+path+' '+points.at(-1)[0]+',176" fill="url(#g)"/><polyline points="'+path+'" fill="none" stroke="#39dfcb" stroke-width="3" stroke-linejoin="round"/>':'')+points.map(([x,y],i)=>{let d=br(new Date(Date.parse(from)+86400000*i*group).toISOString().slice(0,10)).slice(0,5);return '<circle cx="'+x+'" cy="'+y+'" r="3.6" stroke="#39dfcb" fill="#131b27" stroke-width="2"><title>'+d+' · '+bins[i]+'</title></circle>'+(i%Math.ceil(points.length/7)?'':'<text x="'+x+'" y="202" text-anchor="middle" fill="#99aabd">'+d+'</text>')}).join('')+'</svg></article>'+
'<article><div class=row><h2>Parada por máquina</h2><small>Top 5</small></div>'+(rank.map(([e,v])=>'<div style="margin-top:19px"><div class=row>'+esc(e)+'<small>'+fmt(v)+' min</small></div><div class=bar><div style="width:'+100*v/(rank[0][1]||1)+'%"></div></div></div>').join('')||'<p>Sem ocorrências</p>')+'</article></section>'
recent.textContent=tab?'Lançamentos ('+rows.length+')':'Últimas quebras';more.hidden=!!tab
let idx=tab?[0,1,2,3,4,5,6,7,8,9,10,11]:[0,6,7,8,5,9,10]
grid.innerHTML='<table><tr>'+idx.map(i=>'<th>'+cols[i]+'</th>').join('')+'</tr>'+rows.slice(0,tab?rows.length:5).map(x=>'<tr>'+idx.map(i=>'<td>'+esc(values(x)[i])+'</td>').join('')+'</tr>').join('')+'</table>'+(!rows.length?'<p style="text-align:center">Nenhuma quebra neste filtro.</p>':'')
}
const cols=['Data de Início','Hora de Início','Data de Término','Hora de Término','Semana','Tempo (min)','Máquina','Operação','Descrição da Falha','Turno','Categoria','Time Atuando'],values=x=>[br(x.d),x.h||'08:00',x.z===''?'':br(x.z||x.d),x.j??new Date(28800000+x.p*60000).toISOString().slice(11,16),x.w,String(x.p).replace('.',','),x.e,x.o,x.f,x.t,x.c,x.u||'']
function show(title,html,save){modal.innerHTML='<form><div class=row><h2>'+title+'</h2><button type=button onclick="modal.close()">×</button></div><section>'+html+'</section><div class=actions><button type=button class=push onclick="modal.close()">Cancelar</button><button class=primary>Salvar</button></div></form>';modal.querySelector('form').onsubmit=e=>{e.preventDefault();if(save(Object.fromEntries(new FormData(e.target)))!==false){modal.close();render()}};modal.showModal()}
function plan(){show('Horas planejadas','<small class=wide>Informe a soma das horas previstas de todos os equipamentos dos filtros selecionados, incluindo todas as categorias e times. Atualize ao alterar a programação. A disponibilidade desconta os minutos registrados. O MTBF divide as horas restantes pelo número de quebras.</small><label class=wide>Horas totais<input type=number min=0.01 step=any required name=h value="'+(localStorage.getItem(hours)||'')+'"></label>',x=>{if(+x.h*60<base.reduce((s,r)=>s+r.p,0)){alert('As paradas ultrapassam as horas planejadas.');return false}localStorage.setItem(hours,x.h)})}
function pick(){upload.value='';upload.click()}
const norm=s=>s.normalize('NFD').toLowerCase().replace(/[^a-z0-9]/g,'')
// Leitura do CSV, validação e conferência das durações.
function parse(text){
text=text.replace(/^\uFEFF/,'').trim().replace(/^sep=.\r?\n/i,'')
let sep=text.split(/\r?\n/)[0].match(/[;,\t]/)?.[0]
if(!sep)throw Error('Separador não reconhecido.')
let all=[],line=[],field='',quoted=false
for(let i=0;i<=text.length;i++){
 let c=text[i]??'\n'
 if(c==='"'){if(quoted&&text[i+1]==='"'){field+=c;i++}else quoted=!quoted}
 else if(!quoted&&(c===sep||c==='\n'||c==='\r')){
 line.push(field.trim());field=''
 if(c!==sep){if(line.some(Boolean))all.push(line);line=[]}
 }else field+=c
}
if(quoted)throw Error('Aspas não fechadas no arquivo.')
const canonical=v=>norm(v).replace(/^(data|hora)de/,'$1').replace('semanaw','semana').replace('descricaoda','descricao')
let head=(all.shift()||[]).map(canonical),indices=cols.map(c=>head.indexOf(canonical(c)))
let missing=cols.filter((c,i)=>i<11&&indices[i]<0)
if(missing.length)throw Error('Colunas ausentes: '+missing.join(', '))
if(!all.length)throw Error('Arquivo sem registros.')
function dt(s){let d=s.replace(/^(\d{1,2})\/(\d{1,2})\/(\d{4})$/,(_,a,b,y)=>y+'-'+b.padStart(2,'0')+'-'+a.padStart(2,'0'));return /^\d{4}-\d\d-\d\d$/.test(d)&&isFinite(Date.parse(d))&&new Date(d).toISOString().startsWith(d)?d:''}
let time=s=>/^([01]?\d|2[0-3]):[0-5]\d(:[0-5]\d)?$/.test(s),diff=0
let records=all.map((l,i)=>{
 let [a,h,b,j,w,m,e,o,f,t,c,u]=indices.map(k=>l[k]||''),d=dt(a),z=dt(b),p=Number(m.replace(',','.'))
 let error=l.length!==head.length?'número de colunas':!d||!time(h)?'início':!e?'máquina':!m||!Number.isFinite(p)||p<0?'tempo em minutos':(b||j)&&(!z||!time(j))?'término':''
 let stamp=(day,time)=>Date.parse(day+'T'+time.padStart(time.includes(':')&&time.split(':').length===3?8:5,'0')+'Z')
 if(z&&time(j)&&time(h)){let elapsed=(stamp(z,j)-stamp(d,h))/60000;if(elapsed<0&&z===d&&elapsed+1440===p)elapsed+=1440;if(elapsed<0)error='término anterior ao início';if(Math.abs(elapsed-p)>=1)diff++}
 if(error)throw Error('Registro '+(i+1)+' inválido. Verifique '+error+'.')
 return {id:i,d,h,z,j,w,p,e,o:o||"Sem operação",f,t,c:c||"Sem categoria",u:u||"Sem time",s:z?states[1]:states[0]}
})
return {records,diff}
}
async function readFile(file){
if(!file)return
try{
let bytes=await file.arrayBuffer(),text
try{text=new TextDecoder('utf-8',{fatal:true}).decode(bytes)}catch{text=new TextDecoder('windows-1252').decode(bytes)}
let {records,diff}=parse(text),dates=records.map(x=>x.d).sort()
show('Importar CSV','<div class=wide style="overflow-wrap:anywhere">'+esc(file.name)+'<p>'+records.length+' registros · '+new Set(records.map(x=>x.e)).size+' máquinas</p>'+br(dates[0])+' a '+br(dates.at(-1))+'<p>'+fmt(records.reduce((a,x)=>a+x.p,0))+' min de parada</p>'+(diff?'<p style="color:#ffbd72">'+diff+' registro(s) com duração diferente dos horários. Será usado o valor de Tempo min.</p>':'')+'<small>Esta prévia substitui apenas a base local. Para publicar, atualize o arquivo no repositório. Confira as horas planejadas após importar.</small></div>',()=>{
try{localStorage.setItem('misCSV1file',JSON.stringify(records))}catch{alert('Espaço local insuficiente. A base anterior foi mantida.');return false}
mode.value='file';start()
})
modal.querySelector('.primary').textContent='Confirmar importação'
}catch(e){alert(e.message+' A base anterior foi mantida.')}
}

async function init(){
  mode.hidden=importBtn.hidden=!local
  badge.textContent=local?'Modo local':'Somente consulta'
  mode.value='shared'
  heading.textContent=CONFIG.titulo
  try{
    const response=await fetch(CONFIG.arquivo,{cache:'no-store'})
    if(!response.ok) throw Error('HTTP '+response.status)
    const buffer=await response.arrayBuffer()
    let raw
    try { raw=new TextDecoder('utf-8',{fatal:true}).decode(buffer) }
    catch { raw=new TextDecoder('windows-1252').decode(buffer) }
    const result=parse(raw)
    shared=result.records
    if(result.diff) warning=' · '+result.diff+' divergência(s) de duração. Usado Tempo min.'
  }catch(error){
    warning=location.protocol==='file:'?' · Abra por localhost ou importe um CSV local.':' · Erro ao ler a base. '+error.message
  }
  start()
}
init()

function recorte(){
  return [from,to,weekF.value,eq.value,opF.value,shift.value,cat.value,teamF.value]
}
function solicitar(){
  if(!tab||!rows.length)return
  const filtros=recorte(), n=rows.length
  const resumo=['De','Até','Semana','Máquina','Operação','Turno','Categoria','Time'].map((k,i)=>k+': '+(filtros[i]||'Todos')).join('\n')
  const codigo='MIS3-'+encodeURIComponent(JSON.stringify([n,...filtros]))
  show('Solicitar exportação CSV',
   '<small class=wide>'+fmt(n)+' registros · '+br(from)+' a '+br(to)+'</small>'+
   '<label class=wide>Nome completo<input required maxlength=90 name=nome pattern=".*\\S.*"></label>'+
   '<label class=wide>E-mail para resposta<input type=email required maxlength=120 name=email></label>'+
   '<label class=wide>Empresa ou setor<input required maxlength=80 name=setor pattern=".*\\S.*"></label>'+
   '<label class=wide>Finalidade<textarea required name=fim maxlength=300></textarea></label>'+
   '<small class=wide>Envie a solicitação pelo seu próprio e-mail. Após análise, o responsável poderá responder com o arquivo.</small>',v=>{
    if(!v.fim.trim())return false
    const assunto='MIS | Pedido de exportação CSV | '+n+' registros'
    const corpo=['Solicito autorização para exportar o recorte abaixo.', 'Nome: '+v.nome,'E-mail: '+v.email,'Empresa/setor: '+v.setor,'Finalidade: '+v.fim,'',resumo,'Registros: '+n,'','Código do recorte para revisão:',codigo].join('\n')
    const url='https://mail.google.com/mail/?view=cm&fs=1&to='+encodeURIComponent(CONFIG.email)+'&su='+encodeURIComponent(assunto)+'&body='+encodeURIComponent(corpo)
    modal.innerHTML='<h2>Enviar solicitação</h2><p>Abra o Gmail e clique em Enviar. Se preferir, copie o texto e envie para '+esc(CONFIG.email)+'.</p><textarea readonly rows=10></textarea><div class=row><button onclick="modal.close()">Fechar</button><a target="_blank" rel="noopener noreferrer"><button class=primary>Abrir Gmail</button></a></div>'
    modal.querySelector('textarea').value=corpo
    modal.querySelector('a').href=url
    return false
  })
  modal.querySelector('.primary').textContent='Preparar e-mail'
}
'''


APROVACAO = r'''<!doctype html><meta charset=utf-8><title>MIS | Aprovação local</title>
<link rel=stylesheet href=styles.css>
<main style="max-width:700px;margin:5vh auto"><article>
<h1>Revisar pedido de exportação</h1>
<p>Confira o remetente, a finalidade e a autorização para compartilhar os dados. O código reproduz os filtros e não comprova identidade.</p>
<form id=revisao><label>Base alternativa (opcional, padrão: base do painel)<input type=file id=baseLocal accept=".csv"></label><br>
<label>Código MIS3- recebido no e-mail<textarea required id=codigo rows=4></textarea></label><br>
<button>Conferir recorte</button></form>
<pre style="white-space:pre-wrap" id=resultado></pre>
<button class=primary hidden id=aprovar>Aprovar e gerar CSV</button>
<p>Após gerar o CSV, responda ao remetente verificado no Gmail com o arquivo anexado. Para recusar, feche esta página e responda sem anexo.</p>
</article></main>
<script>
let rows,from,to
const $=id=>document.getElementById(id),esc=x=>String(x??'').replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('"','&quot;'),fmt=x=>x.toLocaleString('pt-BR',{maximumFractionDigits:2}),date=(n=0)=>{let d=new Date();d.setDate(d.getDate()-n);return new Date(+d-d.getTimezoneOffset()*60000).toISOString().slice(0,16)},day=n=>date(n).slice(0,10),br=d=>d.split('-').reverse().join('/'),types=['Mecânica','Elétrica','Automação','Pneumática','Hidráulica','Outros'],turns=['1º turno','2º turno','3º turno'],states=['Em aberto','Concluída'],names=['Prensa 01','Esteira 02','Injetora 03','Compressor 01','Robô 02'],titles=['Desgaste do rolamento','Falha no inversor','Sensor sem sinal','Vazamento de ar','Baixa pressão hidráulica']
const cols=['Data de Início','Hora de Início','Data de Término','Hora de Término','Semana','Tempo (min)','Máquina','Operação','Descrição da Falha','Turno','Categoria','Time Atuando'],values=x=>[br(x.d),x.h||'08:00',x.z===''?'':br(x.z||x.d),x.j??new Date(28800000+x.p*60000).toISOString().slice(11,16),x.w,String(x.p).replace('.',','),x.e,x.o,x.f,x.t,x.c,x.u||'']
const norm=s=>s.normalize('NFD').toLowerCase().replace(/[^a-z0-9]/g,'')
// Leitura do CSV, validação e conferência das durações.
function parse(text){
text=text.replace(/^\uFEFF/,'').trim().replace(/^sep=.\r?\n/i,'')
let sep=text.split(/\r?\n/)[0].match(/[;,\t]/)?.[0]
if(!sep)throw Error('Separador não reconhecido.')
let all=[],line=[],field='',quoted=false
for(let i=0;i<=text.length;i++){
 let c=text[i]??'\n'
 if(c==='"'){if(quoted&&text[i+1]==='"'){field+=c;i++}else quoted=!quoted}
 else if(!quoted&&(c===sep||c==='\n'||c==='\r')){
 line.push(field.trim());field=''
 if(c!==sep){if(line.some(Boolean))all.push(line);line=[]}
 }else field+=c
}
if(quoted)throw Error('Aspas não fechadas no arquivo.')
const canonical=v=>norm(v).replace(/^(data|hora)de/,'$1').replace('semanaw','semana').replace('descricaoda','descricao')
let head=(all.shift()||[]).map(canonical),indices=cols.map(c=>head.indexOf(canonical(c)))
let missing=cols.filter((c,i)=>i<11&&indices[i]<0)
if(missing.length)throw Error('Colunas ausentes: '+missing.join(', '))
if(!all.length)throw Error('Arquivo sem registros.')
function dt(s){let d=s.replace(/^(\d{1,2})\/(\d{1,2})\/(\d{4})$/,(_,a,b,y)=>y+'-'+b.padStart(2,'0')+'-'+a.padStart(2,'0'));return /^\d{4}-\d\d-\d\d$/.test(d)&&isFinite(Date.parse(d))&&new Date(d).toISOString().startsWith(d)?d:''}
let time=s=>/^([01]?\d|2[0-3]):[0-5]\d(:[0-5]\d)?$/.test(s),diff=0
let records=all.map((l,i)=>{
 let [a,h,b,j,w,m,e,o,f,t,c,u]=indices.map(k=>l[k]||''),d=dt(a),z=dt(b),p=Number(m.replace(',','.'))
 let error=l.length!==head.length?'número de colunas':!d||!time(h)?'início':!e?'máquina':!m||!Number.isFinite(p)||p<0?'tempo em minutos':(b||j)&&(!z||!time(j))?'término':''
 let stamp=(day,time)=>Date.parse(day+'T'+time.padStart(time.includes(':')&&time.split(':').length===3?8:5,'0')+'Z')
 if(z&&time(j)&&time(h)){let elapsed=(stamp(z,j)-stamp(d,h))/60000;if(elapsed<0&&z===d&&elapsed+1440===p)elapsed+=1440;if(elapsed<0)error='término anterior ao início';if(Math.abs(elapsed-p)>=1)diff++}
 if(error)throw Error('Registro '+(i+1)+' inválido. Verifique '+error+'.')
 return {id:i,d,h,z,j,w,p,e,o:o||"Sem operação",f,t,c:c||"Sem categoria",u:u||"Sem time",s:z?states[1]:states[0]}
})
return {records,diff}
}
function csv(){let a=document.createElement('a');a.href=URL.createObjectURL(new Blob(['\ufeff'+[cols,...rows.map(values)].map(r=>r.map(x=>'"'+String(x).replace(/^([=+@-])/,"'$1").replaceAll('"','""')+'"').join(';')).join('\r\n')],{type:'text/csv'}));a.download='MIS-'+from+'-'+to+'.csv';a.click()}
function conferir(text,token){
 if(!token.startsWith('MIS3-'))throw Error('Código inválido')
 const pedido=JSON.parse(decodeURIComponent(token.slice(5)))
 if(!Array.isArray(pedido)||pedido.length!==9||!pedido.slice(1).every(v=>typeof v==='string'))throw Error('Formato inválido')
 const [n,d1,d2,...f]=pedido
 from=d1;to=d2
 rows=parse(text).records.filter(x=>x.d>=from&&x.d<=to&&f.every((v,i)=>!v||x['weotcu'[i]]===v))
 if(!rows.length||rows.length!==n)throw Error('Quantidade divergente. Verifique a versão da base e peça um novo recorte.')
 return ['De','Até','Semana','Máquina','Operação','Turno','Categoria','Time'].map((l,i)=>l+': '+(pedido[i+1]||'Todos')).join('\n')+'\nRegistros: '+rows.length
}
revisao.oninput=()=>{aprovar.hidden=true;resultado.textContent=''}
revisao.onsubmit=async e=>{
 e.preventDefault();aprovar.hidden=true
 try{
 let b=baseLocal.files.length ? await baseLocal.files[0].arrayBuffer() : await (await fetch('/dados/CMAHub.csv')).arrayBuffer(),text
 try{text=new TextDecoder('utf-8',{fatal:true}).decode(b)}catch{text=new TextDecoder('windows-1252').decode(b)}
 resultado.textContent=conferir(text,codigo.value.replace(/\s/g,''))
 aprovar.hidden=false
 }catch(err){resultado.textContent=err.message}
}
aprovar.onclick=()=>{if(confirm('Confirma a aprovação de '+rows.length+' registros?'))csv()}
</script>
'''

# Base original compactada. Não publique este arquivo.
BASE = (
    b"eNrEvVtvJEeyJvi+wP6HQD+ROCUxwi9xUQIzKJZULQ1Uo5JUI830YB+CZJCV3WQmlRdKrZ+2v2Z1zkOjF9CTZt/XzT0ubuZu"
    b"npG89AAHLZaRx7/wm7nd7fN212ZXXfbV6vfL5Xrx5Xrj//Pz/rcf/rm5W66mXw///tDd3a+zE/Pz6eLDfmMo33d37apdvPvt"
    b"p/3S/Peb+27T/uM/zEjd9nKzND9lV232tr392C7etLvuZr1ZtosPy7sue73bt6ur9f/5f+TVWV6ciVyUiyL/rNALTJD5wtCK"
    b"/ztzgD/mYnHe/W1/l31lfruwQ2erddZt7/e323aTXa2zy/XdxXrxrrv899Xy0nxcu9rvupX5GAqmMFjxWZ4Ee7Ne7Tbr2w6W"
    b"5Ltut9y0V+3i/WZ92W23axZGfKbzBSHoxTOjCPlZgVCAAChiBsqmR4G1u1vfGkprTsOqvVozuPUIk5s1axaYIA1quZAIeNnd"
    b"ru/a3fJvCyVfKbXYddudxW43m3Z12d51q53ZxOxuebn5Y7e+Wy8WP+3b2+VVe9VhQPFZrheYIOSiqHlAtWj/ugc4c0zMkKuP"
    b"PZqZ8P1te2lP+NZMu81+LhaLO2aiFgYTZLUoVAr38bNU9tBgAmynfOHtrOAKYAJcCHJaX+/NFLvLjwuVL9bby+Vta296l+0M"
    b"gzAcYLcHvtFm63uzV+yKVp8JiiUVrCiLdT3c9m232q43cyCkQBA1zE/Usy7fnHX8YnXTmQNluBoFVnRuKrz0/q0YD2nbH0Y4"
    b"jyo1NaXp1MzFy/nVMxO7tJPZdZu79X274Qev6TFo4DwWBRn9v62Wt+u/Z199tTBc+oO3991t99Cv3P16u/vkcr02F+8mK1KQ"
    b"5DTUACnzF9iqs/vN+moffEHzmdDhpEVi09Ri2+3295nWRfbNdz98l52wNz07XSy+jd/15jNZE1xVL4p/3cz7Z7cmT+Mzrj3D"
    b"booKnnePIHI4BUWVH/duOdhiPrDB0WjGooD3s6Dv5bTXg6Rh3ozupu2vZ7XAAA19FxFBFObtTz5T3uO0ij5OPJoZHBNkCdOZ"
    b"idbdZf8D+OpXb35IgQBPa9BTnAPHSYB8OO4FRIMHaFoHU/rzx+XNzbLNvltfrHfLX0FU0t47sVtvftp3hOl4YzqpCRFkOKUn"
    b"gpSWryCClIuaZyvFJNa2D+3qH1ZUueu27WJxv+kM4zZHfIMx3EVqfO5pZqbIDT4wkcvl5e0arvFmffG/+PlUVjZpyGtB+dX7"
    b"7qq9BR4yvNVm/P1mu87M02BORLtaXhvh3NxVFqehJ8DyxfoFpmT4nRY+VGGvb1EdxBqfACHK7Pwv2bs3rzNx4BmIH/hC2zfX"
    b"I5Swp02een7MadiszUtr+YV91gHTCV8/F/Adtwb/99XV8rLnmNf7m/UWfUV2lk3LcpZ1vkSDPk9FPk8zb4TMJ4b5Xbvdbbr2"
    b"YtnjUaHgvDArdC4WX735sPjw6RLDlhS2smJOglH/YOfVq57jLPHri8bDtxPeJA2nWbzovGpyYQ1B5S8Oa949vJzuIUy8e8rI"
    b"kKNg6j19NftOmKdUYIwCpInElhmG1202a7iv5uG+Xl7st/zoTv/zuEJuRdOSV3XHlTOnf7O8cRYKu2xLgygZQ0Hjq9KE4dlV"
    b"1PlBYcHn3/T5LnL0fMOR8wlO8pz/DLXZDfCcidUNkl7GgVZW4kEEI4cmdKNxHc09AsbW37Ft1v2y2+wNjzc/npybw/fmNL6m"
    b"BIyiq1DRPI67c1hWM8KEoliUc6A+tCvztmfXvSHMXDQwarFQhXBPoU8QeaCVESuBwwDFr7vZL7N7g3W/+eOX5R2ot71BLYWo"
    b"CWKhg9f4kAgziGmXRrxervY9y+QwpWORE0FZSVC/JGZJ51nC+U0wFWk4fnfhroSB6C53IIUYSdQs6Q542T9GHZvHFDnBVHY3"
    b"Bb+b8efHygcgHFx0q1/BUuo/Rx6CYW8KTdMZ9oRm34WJO2+6m6VjbBdGDLiN3cEzBlW6M+MTBNyQxDyHxYWzalQtA3y/6vZ3"
    b"v+0AEa9o4T83YN9BBNA0i+ezovmDG6WuWWACcJ0k2shPzbRW2/bGqEY/F3l2Yl+o2+V1drHcnWJJEiPoGkGa+1ku6hdEFPbx"
    b"QIRjH4+4DlMIos5igmiIoiRn3/jV7w/dbQoMrp0gahpYnxCa9zR9vtwCa94tH6wZcrnadhu4gtL867pbmuNyEn80Thdf3Ha7"
    b"DZxZ/mvMHmECbLEiH/OUI4umqvHcVa9csWjCM29fLf/9zkzH8h4jArJzKu19RwQJh9dn4DJmem0jJl7J41jhGhMUdbFgnF6K"
    b"AXlJgiPHPL23N20KQeL1iii+EhsqRznGWinhmID8nA3y88l5ccrjWdEBE8DfoTg8c5K73dLcrV376vKPq+WNPaAXdpZ2evZj"
    b"4Mze9XyUxS6sHO0T7GNRkrl6b0NokoWDv83ex/SF8bn4b7tetdhieCfbYEKzaAg6uge9vGQe282VGTL7JFN2bwW2ZOBBC4oi"
    b"dHBkGA5qrpl5Bdv+DfzY7Xbm4ecX1AxdESzw6ZAF/fr7rLc6Ajdrb9vNnb3bBrWXI1II+Hga0cmczSrnZ1N4jgBP3zIfxS6Z"
    b"HdMnqN4wx03DHJn79f4SjuIGjKijybH3PMxbPUWugiGYh1zkqZ2a7OXnf5lvJsEgwWS1NGuQWtHhJe3gKc1ejQvKz0yh1w5s"
    b"M9Z4yy2oY5DOeQ68bLM08tfi62/+/NX3H75685qOrksyemEUL5FaN8aOs3J65WSzwbYcZglresXq3uopmA+Y9FnDFG7Xw4Z9"
    b"XG+Wv5oVaG9hRS8kEfswgCKI8KgmEI2Ked/96s6iQVw7ReEOQgYOgImC8Knets+DmU/5fjyXvYB+lmlRTNL6+/jV64cWxPiR"
    b"xkI+aHvV4K7Zq8ZPCXzciAC3oErBPBy2g/kjGmaOtkhYRlzyCGJx0W7BkmsY4WXrJA5gILuWn4cgkp1w/DFPobyOSjcXIoWi"
    b"KYomsRDyoI1r3sZIIkgJ2QesCEZS/W59d78c4w/Meb7Zd0tnXDjGPIUhhaLfkLxchW9CMSzYzPjwaZS++Qt2ERGkDib9BNuN"
    b"JKY2TNACWDE3OYPRX+bp/mZnVv8e/mWN9D7k2fvRLUqgJMI2nKUON5dT/zN07XxeLJEPTSwwwcgkWHujz5mRJq+cddH8dDmd"
    b"pp8LEgqBx4U9QgRraTgA1BtQ7Fk0ZxRMfQNPuVA8mrTWGkQQOfHeYYb/PXWjfPVVBizXkt5+/cV/74nAi2ObJa2YiAhKBxrq"
    b"kWpadjLYbeALTtlddEoaIhT5gcUNglk6a0kxi9lzHxC/+BVWlvMggsgXegaip/j8XKYAJJ2T0qkt9OfEyQk/Cx6wpDtY9p6Y"
    b"tNTlpjSqT3AyB40rhUUmV4Lxu8ZQBwzucHhG1m2uxYX5xZpI6QnIIrdSepGUl0+y7cjMzL04jUno8AFmvZ1YcYUmnXkyYIZ9"
    b"e/6nGa0cMyHn0a1nrDxrx2VWHmatyTIU4S7j1/mh/XV4oeCupgbHE+lDOuuDysF973fqVQOjmoBqtL+w8qbPZuF9tuLunQt5"
    b"BU2Febtc5KdPcLbcfP7XWC2FG14Sjl5YpiN13BxgfoWW8bebvT3FjxdBJFXKJLLW54s6qYFeQQDA/tYeTXjLbOzOJIcsreMK"
    b"1CgOVBMxBFzU1IGFlrfM6UkyuuBydd9e7tpeAb5dXkyz7x0zM/wxaOaYixmCtrFU84SGiM8Ai+zS91QXeAGqA3qclY2GyEkb"
    b"JZ09/Hb7sL9tew+X0ZL3N3DBuNnVdM1riGUx2rc4aJ0xkl5nWMRHJLEIFspIsfhNdZ4QKtameHRr3tb29gGCwg07Jj7lQiG5"
    b"Dg4xDdZKCnozZYfzSebEEYAEvyH44Lgg4sOXHRhJQQQqvVdosx4csX2I0B0zSecXRASZFsnc04NEIGB3UwxhOJoiAVxFUv6K"
    b"iEDxM8LPSeE5Dd6yGULfq/lSH7NtJZ2yuZASHI88fz9T4mwyg/kWhtFfj802ikTIYoKLq+D4/RXrFTFgN5v2bggXWO+y1X9A"
    b"DsXut6yFP1+460S9IghbBh+TJ59xaoab99KeLhKfoPEnNGEcGiugToEZfZil+ZqGxzJDS4rV4BACCkVt3z0CEg8ViXYjhDKF"
    b"gBjrbr1Z2dmMUSA7c5M+mv/sL9bstHqTvkqGK8g+lK/IX/uhNGYLratykBKMGrtA8qVCkgqGMbpZRcLrPDdQeUiuz67Nlbnl"
    b"pyXJWsYN4geiiuNBxHhUQWHU0TCfri+2n/WSBkREwjWAKdtwKFjZV1dLI53YOC9nM7Gcwt7SUS7zjL5frG7oV0pJvlLLA2b6"
    b"cfmnVASIarQxE5drw5yW8JmrUUTibynAIxbt4hxFwgU4RRa0N3vIHGPH1nQDNAhfh1xF2ExvpvXVmx9gyZ3gCazfTOfr9c1y"
    b"CxwQI5YU0cpg+rHS3WSf8kzP3HsDkiQFz3XK2PhDKPAfkOnR4AGarhbVUUY+sO2BGHbV2YfISGJTsNOoPreZk2xY+ay3ditk"
    b"my4Xsjze/D1nnQWVlIQVZQS/zm85CXeSbPp1F1O8AZqspsKgPiAMPineQJMYfkLQi6QA1YuFsJLrzcPmlLxpaKwCD25lev1C"
    b"U+lNjCSYf6YRLpAHprQL6igMEDQxOlKZ+jGxNxrZ3TCITQ5MHwi7R0hU1yREAhNE2oUaSXSapGWyVafsBtVucYgEpx8tr6V2"
    b"pnZxzb44BZFnzcEIFxss+Nd9zzQv15ud9XFdgKS6auGKm7n92kcVwi9Pkx/RkI8QNjn2JWbckBmDpa2gAqQT5WLuavu8X4Ft"
    b"y8ghm265pq8gGhkfIJemnRB8Rnnior1twcDtJBkjPhp5x50bJhBLI/MWnqAKk8OHGeqnTVDZC6GpEJU0UjqvTJgE+3NRsDgl"
    b"YVmQVJH0bsVzgwjLGk4K88KAZQXNDiwr8oAXdhLKBm/vhUoh4K0S0jknEgDO/9PnqLbb7NpohfZktFvk8qGDYkJs9V7mnQb0"
    b"mnAzowNpw2U4+D8bLmk26eFoqaz0fZIFHBPiIBXquaxiZZBYQSWT5tncvCUVQ0oqOuQz5BCQo6+W3ba7zcSnAtunggFLYp+S"
    b"zymL4MFrhGZuhIBtSoRxHnaeFdTjWhLRiiAWJNY5xpPtexdN5u1F9RNQ9tvNhZHYJ4u4p59m8jSmiOKvq+jXReoKcGfpsr3o"
    b"/rGG6IzBRtW/waCD9idskUCWFFmFyINt1Tomuu1lCy/7l/+8Na8EWFWzcx7ASTUlSRsvZ03t7Yw8RW/owhmqEQEeqmqe5AbS"
    b"enYyN+YOo2gCq2l+uG8mmozT3WW3BD8ssgyV6KFtFpigbIR+cQQ728ErscluNq3H1bgl1OQk9lp1MTNscdDYZwrARrNHylGJ"
    b"QuDwojZ9+RnBHczPh4Npxv2yM2eT5ad9oBUiyBocoeIpulBUsCjRk6gXwRNS60dYR8bzmjCNVPT9QAShDzgCzDu8XE+T2zoz"
    b"48nr06zr/X1mKbLuYf1x/N0bf2+9YgoBsk+wSmKpZzlCONZvpIZuA/LjbSTKh2L5BGUtYv871sGFuXoE/ZkQpDIQepDeW8Fr"
    b"WII+zrPddszrUlFHDCJEnBFzJZXhvSF2jYq+ZogA2TBNjB+aLxvFiJ4dAmc02wkrqZs6u7mDR7YnQE5Ae9+tjARc5FZhWW5d"
    b"favdure0Il5a0dyKilaEeUb9uqIRIhXV5XNe3exznMx6Xu+35tgYOYOfS03nYh/VitcwL5MWfGYWRUEODjxs4UYixyt9stvs"
    b"o/s1GMhtCI6VU1wq5/BXp+xCOtcEJkTOUlJ8MI/gheEOe+f4Acfe/ToZxF9RHRoRNK/K+9kzICYtpxo/YzqJOHhfAbQioEb+"
    b"faTENF1XHg6CzfEcxaI+5KaV4KltjX62uaLOSR6roevZ9OKmOMInFCmlgwFRJRsb4URK6Ij8WAuuY+FnPAwwkppUEij0M6pP"
    b"aHBJJ3W8XTUlU9c0XQCXAnoeGy4aU2MQF26vjgIZvCm9vHuxB3HQOeX4cETui5yTAxEsAzzqi1JxGyi+iHwHLSKECYHmr7iw"
    b"FE7vD4ZDBJEcX0k+YskwgdVuub1f7i7av6XmBOFDmFBip4p6TCgMdU2I5CdU5BNURdiCetp9xbWZaoQmwRameDA/aZXGlvOT"
    b"chGPDamKWJNJPeaqNr6YSg6kDhmqwjKBr5h9tEaDQSbgYZyI2hChEj+8dM385BFrt7naD0UNUEkOc3S2y+3u/11dmmX4saCG"
    b"2tRXOMGLfsYTl7S03LshgVI4UlMhZ8xbeh2AnRv54mpjtI9v7j/N9SkPV1vWhgiS+n7Uc/m3grWjFazKnJlmYGpa+JX6+h27"
    b"bMnkGuuJQLWrjFqv9CM2LG7aamjVR4qV2rcpWevC0K7Izn1znxXFWTEFfdLZufgjn9Cnv5M15M117GRcdDQmyPDCOY3l+/19"
    b"t3lYbv/YmBHfv8k+/+L7r7/68+vPv0kND76Hhsi0xeHhRzPW0sjMS/OgjyZNpByhkTXi7S7shW7LcATMOzlFVMVguBk5rRqX"
    b"yqKxLoqz5kw+G1RzpKGCKyKAG0PNGh54npdcNWIxfA7GLgkYBEFVPJiIVXy0vPQgWEFnVoCrSNQ8WOHXqmkvkEfKTwuCL9Cz"
    b"vkDSLwiqi6knyM8iJ9U6BC1eJecJcF6QrZ+4PIlyZOACIdnaKoV+PpnGH7yk8yphF+uj+Ow2Hm3PL2bpeBJxX7BPiP9S9gw3"
    b"ObYmE1Ik/AJzDTOT+86F+m2BEdlMiLv9lWEenmkfZRv5LItAKYKtVcAdD9qmApMUGZKunfWWzGCLxwSaHoLMg2nFD8kkAB99"
    b"Soz4VCFYG41dySNXk7f0YTCBjk3R1+jVsZfNfAZOGk2Ni496X+u/JouHSqn0fQbMit1B9s5YccoIhV7+EGEmH5YBsCarF0Sk"
    b"HpBGu+za/GrKVrrZLO87K94IfsI1PSxN7LBEi+5c20z7LvvrftXnJgGiESKwkIAHLygaVNrSs84IDnu6bzcdTLlPd2PmVxTW"
    b"xY0JzaJKAcYrF13kKRByaqwrcsbmRSoXZbR0kcCF+xDHKoxKW5HkjrgS4RkmohVO1rvA2SpocT2Bi+sJEFXYGdKAafjpu29+"
    b"cIqSSOyYCqGUDrmyV72gc9Kj87wjMZYFcfHeOUnTUzW/kDJkVqPhpbu6aC//xqNV5Ni7MGbFC62+szrMacjuQLUAsz6aoS/T"
    b"YjBJ0QPrLz00Eebi9VQwEp9IzRazlGIoxSxmXHJiaeoud9Z7HjoYPQBnyBSoYGFOEwDpbn5nhgeX3hCv0WuD5l+vC4B/cEVD"
    b"OEhhjQWIIOSBSY5XYmtrP/7y/3Vba2Ja3Zhbk21+u19erZFqCvPWZzQfnqBq8hlBoWCVLvWyvHwYHdspIKkIUFAshzUf2iLQ"
    b"5k7S0gGC1pgUqNojFKGoZp2aSIKefkWXrUC1QSDLncQEiOTuTc+C9xDxENZgjwlSJ22d3Mtz/k120r92N5v1dtue8qh2+zHB"
    b"KI1VCvQR0eY+gOOkiBB4KlSkqMZo1bL1NFzxLT+m0h/SMixM0IGS8BTJskDR0HKBCUomTaA4f3JQIGcb6zwsiGkSPnjhgleE"
    b"nGcldFc4XlwBVVTHqNYbgQkytKjFQlb7mzAUd+UWtbBBsZjgIn84hLs/rva3Lv6juzGy0YrWs/MHU+QIgre6SgonbxNlTtZO"
    b"YH7HgFXkhsFzp5OsI8fhRN9Gq14lIQZd4IkQglRLwgSZfqPHCkayIBli7tR51hE6LCYoGg2NuYNXWcsPO3IPFdkWQcoi+QTr"
    b"7qrrmYa7eDEycmUEyfHGBK2TDjyeu5ODTQcVglYwSvrLonWYaA8xQevYEoJO+QWjNXs0DkzC4ykMoMIWLfNfwiz5FCIUiRdv"
    b"yPF8zsXTdG46bAjzAnMrQYnFBC0WUh6v1h4Fa11WmKBV8m1UC/YVPPF10lPu2UIfUNhCxEIEnpj4OyKTle1eb8Cydb9Z3vVi"
    b"Ny5AK9hl6Dl+ULuS8udjKkEbXaSz2dMYFNdkM8wM12Srk7dIcMdZ8iguIwATmpT8KDxmMJRhC9aOFiUTQcmwg+JipAbbIEEi"
    b"qZGWO8MEQZMP0GHZMIdlqiEfiStjZ6ptoCMiFPmseIvWlmIezunt/lcjk0B/ShbKGeglSWRQCftT36Nn5Zr0XP677c+zg46q"
    b"bpK25xYPp/HMGpebzJtoPra9wwPUwDEmYIweHos6DaU64xtqPddCEqOvStgq7dl5xSVw3cdQChtUhglBeXDiX8YKdWrtXBM7"
    b"IZP9XfHoqW5l69BZhLA0XS+wcClZp+I5PgwdGe2WJE44FOqoFpgART+r1OjXy1/GUo1DpdZxT1wTH/My2F+NhdYD+66ksr8k"
    b"1sLU0f/e6rRghWwsxJj5tkCNMwWuaaUWmCBIGVrW62YnEF5pIslKknGBCQXNcGO8wp5p4lywCL0tR5JSAmUSwE7jys9DjmAo"
    b"6oBVNBE+HesVD/p/DaXgvWhQTzo48/18/i1AXwKagSLybS3iz0BKu32HCppMJ0Uhpo/BtE2NlCzYYyJtBS33JBTpoJTkid75"
    b"B5fV6GHsUOV1FPeTcdtsHxpMkDqQCKMZ7QlzE3+u+vqUirwBIhHOFMTBvZqqQ5oXyHb864M3oqyAnXzv9kEElc/zH7e4aK3k"
    b"JyzphIeKcwftUWPF4fO/nIkmsK/hIQuKUabsa373apBscZnEkUf8WLDzcslg/slxNThzXoqecS8NhKY8SJNmoQELiqQR3Bqh"
    b"vPfIjV73k6DJnXmWPny6zMgB0UGvXlpnVLNy0rSqN/tlO3mYdkvnYGKA+jcDEUTanu2dkIPp7d7AwgXbIQKkTTQptj7VMb+E"
    b"Xhg2TbY/+WMK348iO3nvSdaFIZpFtw6BUya4yP8M4dKKaCh5PscMbfSKUaH487sv2GV2Y2KCyGeGUIdR22Ff2+IsF6jnOSIE"
    b"115T2co90vEMSSLH+UPbGACfEIkB0MR9tvWPTuedHF+sDsbEBEUfKgQyRUlxJgTctXQaWrjW0YgQVJXEEypeKfFqnBZK7oxm"
    b"oZDBJUFTkhw9fUQEWCjU48HxZrlmmfzUguqyk9GDPRGQbVIuMMGozhQkyppTafs8oICyMJgAQm8dR5SxlCusl1slwugao3iz"
    b"XO26zcr7GKpUoJoSYDkoSedqnCVKzs/ic9+olmd37XJNStb6A5au5g6S4yrSzEWjsDA/aGSDHyLzDC3x8K53ShmE+fA3uoj5"
    b"REK3qo309OTgzHslShJEhAlBeAXFR1r0wMN+Ftkn/fMx0n4ssk/MczGV/PtkMuR/udzu/tgsL9czvhJe43KBCSCsk1Ua00Xf"
    b"MumiSBcoaf2hkurjyU0Y5tpNRtoVVbS46RRk0V0UktapJ2PCa2+HXM1RfAv0u5KWtUYVC8BdjwKldViux71GYY8WHqgkd7Eo"
    b"nXsigeM2aih1CvWxul8uO9frS6WQ8J10dY+qFJLXoSV4cn9MTgo08JLU4zYsdgbWAR08hWLd5lX5DCgVdSUiQtBZWS/erTeQ"
    b"9btgGvYarrO8tUKSYeeuIxz4//bmmepbsm/4L3BBDxWpopN47cXiDioY9FFV0dJq54rHq6yRHCe5VySKUR+oHsqN7Vy9FakZ"
    b"l77EkciUk3NxyoM4vaQitdNSnEl5DeDGfnYG5ucETD8qIgRxBZrVKycvlR9xI1JwCsOJSNoYf4PHi3tihOXErCqyQ1AzBcQ9"
    b"Sa7VJB19v2s3OyNQAqHgdJmK9J/ChCBgTx90ydogKHYafUPWipa2z58OUiP3f7PABLPHSeYdsQ/9WMgUBITnIIIuFnUSwtlk"
    b"18NDvs5uoRyfa6ERYeQpeBfsWKOylWohFa/WvJ6S971ysJOIPEUf3MUx4V6hKRe2BpouecxJ1/3zXef6Tn1uHa9z4GwytE+w"
    b"9Vwaeq3iHT5jnT3hNfH7efpjl9Dl0Ce45IXEyyjD4oN+RnQQl0vHxgQRPl0kOePtge4+H74iYSM1ibz1CXXYSJsRCWncIXMg"
    b"XVECUZNugGmIiPsgf5X1rNiaRg64PTFcRfBFdYCvvI3xlR+rFIjGIC6hXsY3jinWMWW4+LBhvwqMg6+7KyrJnRgGOJaZjMcU"
    b"FCQiUR3eQoLQUJkNEYIilfpgilAiYVegRGsYuCE5a0V5pJqFUrqQztWQHtKYoGiego6HAnoxEq9QrrqhL+9IDyuKqvFyVv2p"
    b"KJ5kAfJj9xr65NDU8gRaqt35O2ZKNT0hdX9CnhdECgISpCezIFOJHW54W/YGE1RyDr0ZcDCMn8Tsm1tU1IOMrgmc1kkzquIV"
    b"yB8L9rj1EQoN8TtVOmVYCBP7Ok/COs/ZVSxszKFAid3gxBDM++9bA6/3K98z1GZf+OVgbP3OFC4+gYXrIKpYsYMaOoN4Lg7J"
    b"BQYGqevJC/X6cKIkA+e68WLCbObrCQNjkkgXeb94bIWxrUtD6nlGDq7KMh4Q3wIhD8kfIpbix2+XcLloiBBEYGvSYu1AlUqJ"
    b"8rdFs8AEWxMzZfzlQ3s5FA1SESbYYJ3nRoGwUEwocQkcfXw6iOYBS1e/GOUeJ6+SX8tsUoemsHLvDSTDNgTH9aMoZsthnpcX"
    b"pNu/tdnf13/rsvW9JoKTROmy4JNABKhg1KR4vO8C3A+Wrd1mvwwS48nAFMmc8ioF9JYAjUb0gp+RsxpLmjGbfCQ9jvBn19kp"
    b"eSjciJhgm0OnIPoX+OADjIdVdCo67ccsjoyukznJmsEEQZ37T1w4QSckDkwoWinju6DIeRJD9i8C97rPKcVBvllTAFr46KmT"
    b"sAqSzEnFZq1ZWeGaKRiZDfLChTSH4EKNrYEMUzIft7pZZqNLkZ+yIne3r++cFjzN/8kOl3X+NbvKznxjTfzca3qF9YFYgenU"
    b"P0ylcZhjXtLBS9uXQc5SRhPlYrittMNjQpBYO8t+8HOeQLGGHklzlKkcFPSYG8sT+fonHpfcprrPdZmzWlyd5QNL5oprypxa"
    b"Q+iacVW7P/4zJQ+5mpqYoG0FEzHrJeqbACKBdXr9OFDKysXAyudYp6fSSD8Hy1aQ0sSyIGHsDc/AIUArIq345S78HHxZkCg+"
    b"TCiOUUVxtuy6D1s6+TCGbr1F7+PkICaYknwEGEeSwsuR72NBuRImNIsmtbq2F+fENrq/djunWZ2TlBU8rKA4MsL9DlRlNks2"
    b"Za/h0eD5KohDOumM6eMvP8Tj6pgTUtJplGFxfH1sAiOFwAce7N+0BBhmE3zsELRJuoTm02OnvCwv2LvWs6iChg1Wh934JFSW"
    b"6vH+mDblHhPgcKtHb9V97BoJm4QmC9L+RvAM0fz576ur5aUNsrBLGRSpRGGAYgqSs9VqMAH0DRQXVb5oXBQB1+hr+kZ95GuO"
    b"e91+ljygpIDqIGDPNr1ybheo27UXnYjHLQgQ9PvIeaCjY/gwmiBotujA/55dtQzNJ/T91BEHpZP3svJ+PXNB5p5n2ytK46dy"
    b"YlSNt9aWqcF6R4klMNI67XZ98/vW1dkSupZS5XmtXPu03/u2ZnhWOZ6mDVIr6SwPF5XPODeYN3jhQlARQVBjcPkIrQcPiZfQ"
    b"6fL6OSEEORugzdFu4uXi6++zPo8FZXhMaRZTXgUHJCmQDLVptDtTPMrohaUqXJGCkxQucA2UKXlMTGHj68xlV2QzxDECibdP"
    b"WVtZ8tqRVMM3XozWj4npKrq6tkhLqVNQHx7L3grr8MMEW0TPfyDLdJXKeAqGFyXBzbQit9yl6mEFbDxHCd46XXIwBNBosEOI"
    b"VKp6udlKih2U1ygP1QO9WW4Yz0ESqu6b+Ihn5gQVvRZ1fy3iO1jkTEihkxv3RpGw3mkOriZwwubo1Pm/YPucJ8gn2CwWpf81"
    b"2BLP22nY+mWW2c0ME0QI5/VJZXti7u/BSZRCKuiiijrgPnzC3ElUGeAkxxica+EomIfrNcgxOxIi5bOc1NQkxZL1IjGzMZu7"
    b"991R7Sn4bp8g++z6yA6pUJJIhsXjYXOKo0Icn0NPVvNNd7P8j3U8Jffb6GPk2r8FcPGDJwOuaB6DDv6GeeoElSOEjDFgb0sq"
    b"fzqXa8gJd1e394zf77f37d8v6fmWk9jqEoCkr4QZFbdWz3bgMFaNsGzKqxTPySTQTHSJ4FwP4CqqF82Ee8PDuc2TRLuU+Sx1"
    b"drZ7lCDSCUJSjDhS8cu4qIZgMpgQ9LApo14363H46ovvv/gamtg4IRfVX0ESLUXABGnbhrGQ0q+Eu7mz9gGD9qNKzcvoypig"
    b"SuI5P/aQvH6VnRsx700KVdGp6fRqsuV3ihSKpnMzF1CnrBBTUEAbKUPCAdkYHkwQacPK0fYONDi5aOWhi+adiyGPx1Y9tyfj"
    b"jp2UpJOCMFHxpJORWkMCZw0pUr8YnMK82DURzhnm8VS4krKPMiy0UKJISmIsTg1dRIZO2EbMcXifOAXYxoTHpTsUlPIpZ5VS"
    b"uWOnQl4s10K64VcpUfYiwfQquhsuRVvErVe+1DTISoMiC1PzI+NSmOR8V72GMH/1UktXU6Zgs5LqpIUsVaCBn0hNJ9L0F/Uw"
    b"UtpQhjAUxqjD4E90Od+04OwCX5R1kN5BhSxzZ/6rNd5erzd37RWBaAjPdtUkEgbMw0EOIgXoEqp8gs0zEc0MA+NxO1RQmdbF"
    b"0jSaOd0+b3t9vODnApIwwdykmp2XJxf1zgRr8p76bh8MU8JzI5O1cqjKnzJZXqguqFANcEZYqngWZWebPBmUg7vc2cB4cChD"
    b"QbLcwfkqMSEIAGBFhr6eXUJWKChDBasddeJN9gibhLq/tVVfurveawzdqkZrRFzycfk9hBBq7N5Wv1nf7Vd9RaKL/XYoEMlu"
    b"b29YkcRIIPTTzB3Zv2UpwdJvzprdsV8mJfky2MKK/7Kjjc4KacHmTiOCOXSB7vEkVRXDaQIn9AHtionfzbOTi/XmyvX1oX46"
    b"hZRHiSCt05LxBT99hk5/RATXCk0e5pIx7RE6ao364x0LKjQB1TKc41P0Ejq4T9BQ5uRpK/r6VUyTVEiwxlO0ZQZENYP986Bn"
    b"52dJSJkTSKWTkpyaUw6kc21+oXTT8sqQ/FJqQwPgGxvn2t7/sXVi7k13d5r6UI3Xxnlv5klqU/bnkBqUnYw/rexnbSGfy57I"
    b"TWfLUAEP79PYIOtgfXfRJj7Pfo1PsOxd50/ZusQNbICDeQTnVMa5xfjl/s5LW4vXgVJeOhuPq3OCawMMX2aaLr/YJ6i0bvNU"
    b"PGtUxARz6pQ4IBBZTaoX+OwRsqXCqJCkqI8ZzUumna5jKQeQJIfCoT/r7OfSsJSfK35KzjqlkDwWdCiNLiGxLIJWOPo9A6+n"
    b"Ii5dn1DF3IHJkNMhbqzgUSryHPQJ1M/qC/RGpwffNZiX+mXgeo8LIuiC5LqXM0KrSQFGw5EbHlTS5yeHhO3qSSb9vkIrD6kp"
    b"ZF6lnCRmnrhwu22XZFC9Stw/kn5QuUain1lY7YtOLgvpiSZiMkWECFPUSHqyq4oQ5xXBIXVvspOxKs4p/wEaPIGYoGl5+Kce"
    b"Xe2/hGSFrf2jTCjs59YI1QcBXq35oWs6dKRhNWbP50NX5zb75v1nWSEy2+5xvYd8UzstGpqK8fDWuXbPIn+GuUAjHUHG1jbQ"
    b"rzjG37McDTaCh3LRRNoP8XFxDMVLHIDCpiv6hLIvIXSYjWBXZF/p+ASRbR7HlS38zX1ARbfNWvnUv+wD+kKM2g+gyNMWCq7Q"
    b"RcmDFJZbaxIyUujnDGZAo0s6JzVzTmyyT8PPTlA4EbZh83zzbxnfPD882SHZl9+NhtfMLO+CwErkKlcLn1CA71MxApGViIbx"
    b"nU/DBfAOsfTCldV4zQNaYywmiJy0t8AS2PUQQjumqN96obJopKImQ4OL9VktDSVygksEZ4OvXwzOJqZggohIB+mg8nMuqLyk"
    b"fi5EkDrUZp9rXrZ0kk9wVUhK/uGMlcLhXsySOoZKEjCuXmperjxxidw3+oBR4H1rK8+afbkxTK/to5Myg37f/WoO/tfuh2z3"
    b"z8tVcPytwOERYn1Gnm9+rk6oT+hTsp9kEOLhCnL8YwnfiWj/v+AUNBQKggelKEa9lXOU7HNfyV7H1WyMpAmSzA8Ytz4cVXzH"
    b"H1yQs9+nZCcPo1fkxWUmBm9i6ctxZHtk2NDkGQ+foszQOv1KetiHhuexBHCo53rrOjTyKORG2dgJ/VKT0hTO2hWrBNx33fVm"
    b"edNtBkXMyYRD9mrxaYGkQ1uhtMj2t7tNe99ut6E1DWGTDa1BMysq4gSaqxtO+S/zi6XizxF0bYLiYuXcCmYcSEXnXPVdvgR/"
    b"S6bEihOS5XCxvrz8CIuz6rhWABhLUHCZNqtwmZRn2dyPinMLQYVCYStf0OBgJBS+5XqAeUGiJ+fD7167BjHAJ+GAws6EZoKS"
    b"6Cg+wbqt6oRI7G/78JzCt3jheik4zJudyat+VoMaXl1NljtiLnza2XaB6z7BMmhmTk99rYXNE8cEIUKN7EkhsSUJjsYE/bwq"
    b"U4XMgGa7KhLarJ71dFRIYZILTFAVXP5/HR/G4Dn5mqBz6PTufgWn+LHrHEDZiNmiLtnIwWMaVvKoWiBUm4chy+fU6irkHa/I"
    b"JMEbL18IzsbLYoKqn1lnrWj8HyIU8/IVaeUIEOKvb7tfrCteIPGdDo8JCmpHPKNQXSGHI2IEfVOvWUJ1EExx1T1AfYL/Z+hq"
    b"e227uDAL28u/FUmVTMei/pDoqMLjCIoDzDOxf6Ha4OrAZJ9kniiSQsS3vi9zmKfcj32Hhg5JuwYPvsQWPWlRZdSgMrYPV9MZ"
    b"1333rYhx7/2m++RdX5LfDLjZdTDDtd+fLgUkA6BkDg430dR0XBllTBDigBNrylkHbjlUpMmM0ps9LFucqV4hIUktMMGIkWkr"
    b"bOyw2Oo3d8x8JFk117ah0v/C17CmogAiROzcc+v5xTMh71hss5GYAGVx8iODGUmNvbwhZTIwQdBGdFU0FUdrAQaQ0ezCp+Hg"
    b"0QsCJ2kzpeppQVQNcjQKhOY6wSQnx0fCnbORcA2NZ2qS8UwVW0b9wHvxZ9sFnRxViuUTbOlJHJVTsSqUlwrEQzgXaINCvysS"
    b"IlZNNhmJ68LGEsWCWggN7cyGCIFsUSVqIXhnUozGQREYBxtiwPUIYJOEI1PxkE85oTE44KdNCu5IaQbBCUHh8kVTYzTGgT3Z"
    b"37Nveye2c2sHDfwaWqWjQcUz6kVV8/OTiwFIuloxm/39bnDerXfdaAYD4s4swNbGOQ/lEON9af0vKMmhArsTja8mS36mpPVd"
    b"Fn6NDSguA4bmX7N/89tloHJXUyhy/AAUFV2fKny7q1k1BUv2GhX00rrKAprHkPGaNsu+pk3vpMu+/++ZLpqqLAV0pfE9dg1q"
    b"OYjAnaEHv2HV4QjP9tocuF+MSGvDN8MMwoa6ihFBpdfUr2XXFw0y/0XOs4aUIyAzMuPLhiAMFYLOo3V9zdE1H28U1g0RAIqc"
    b"5AFjgqKqeHWwFQ49G3hAjREUtJ7DNaWraAl1qK2atWsr1UGwarsyX5HZhKGb9tflquNBazqt2lULYJmC1/v9PfR+j5Rb84dr"
    b"6PhWjRM6/krhaX315TtrRNx0d+sVkMwCAkfaZLfLG9A0WFjXARoTivTj7z9UrpIqfaaIe4mMjuFsSbayOTzLQFYeb/nDcgOK"
    b"TmKKtnctKtcDZdv18z1YGM52XUAPVkGSGCumGaXXjXl7vWx3iY0T1gyfowDZggR2+Ssp+Y6XgXxTmImK7GTb/bSHwpF3rsIe"
    b"MoSfffgKf0/pGk7ToFnCsf0ACrfE76FW+P+AWuGvDet6cKd1aqM0iTx4bLLGrq9RzYOdE/v/MCl2gYcAJBI9pFMceYPCLM3A"
    b"N/sBM2HYIBg1AYV0BpVCJQlFYwM+g5fRqPUUslII2VUjTIkYfQRHXJCIV50niOjE9D3LVfKZPSalCTe2wXOTCNpVoazo5h4R"
    b"7vYhHu42NubK/kvX3ZuPKFCosPkIRHBJT7GPQBbrqIfYH6mgQ9uQI1mkdNb4yk7doomy7G8qRi4JMihzNfs2Xz/2bS5QvHCO"
    b"QK1DvCh1FNWHPTb1yAeRLkIMySWaVCxAU/1gxf1ttm1to927/eXHNT98SYcvw55BMxRJL74EDNe+EkkG1wRN0YzrJ76ReHB8"
    b"SqxBXFON9aj9OueXsrbyIeqWbv63zl8MrkA710sgghc4UFjL69vB7vau7wXGATW2djgGKolRGs+LNNpx1tQHJFfdg7CKTLdn"
    b"iI0WJIMdE8AbX/C6+YT/+kB9lWBYTIjIxn65Bi5ZP5mR4yMIuoc2+FwIfmlxjsWd//hvYvEwKWylCbaO3EUPm2sUfwDINSlF"
    b"hJm2qpgfLDSjkqE1wZIqEIuficEUkrAzF/eVZmeRdiK063Q4YoES0mjcZnVcbcxXySOp6W7ZV07qxJGMxmHF46/48CsMSa6F"
    b"tUzp+NGMJ8ZtgsofGICsahmWcX3WVS3pqlZhDE/1tBgeDCcpnKvTcljyPCZhDENqChkE7lfRsCnfmLVcXZr15PuiYQBy1205"
    b"CBwzVh2XiYBHk3R4FRGc4wbIH6tXmQvdB6scCyJsIh8mQLvt4rAm5px1y8sHfvCCyHZ9J7mc118PtFzzx7I1LDAhqGERN+n8"
    b"W+bPgDzJZ1G+LuhD6QpdVk870KnJ4fvjYuCKpM7ohSN2GTwYV8s28ah4srL/uggS1YsJOrxR/py/uYAuLfAJq6Frfeay+A0H"
    b"IbMVyBuoEVDZh3JI7pxc+efE5gWfuI6yp/NRhpD5hPr0bm0jCsyT8RCk7OHvJStVuT5fmJ1PdenvR2sQBCu01iJkBj3ZGgnn"
    b"CsIYIBxzEkfPMg7YGYSCgvj5YdFmS6ybvkm9oBXwMaGwTTg4BI+r7g2He1ias47vcXZmLt2Hx8C4Ffy+H/cPGPdRaLaWFyGQ"
    b"NjPVWMeHvBLsKXDniRCCUZGa4m6ItVqZ1c/W9vr8HkgmaEiBD7F0pjTJSw4XQ+LpyPWw5ICkhrOforzAtckrBCnAIPKUrvfB"
    b"1chY9Rpe7P0WRK4sBBEE5UGZ6wgGi9EEQYMUhppfxvPoMsZXEWGBcVMuCKFZ8CbHMLA4riLjgtLoWPQPyAxL39Zxt+0kOEPJ"
    b"P4XYAa7la4AQQedJt5eaNmrqUozmIWk8K6ruK/PQ2PTY4Z3MgKv8lQvZFPwT8Di5VJKwnQLXonWVSg768UYvSVC4GkPUZFPA"
    b"QKIWTXP46lx11n/1D64+NsJxEZaYIEMvWqK2zPr+M9FAjEKkmAwZFwMVEKhbVoe9PmxpEuvsScxN0bmpQ3ZINWWf4c4eYZIb"
    b"HldRIH3IFdnr7Oft1ko874gtK7QqSapPI4JWC62e0SIhqX9MHvCPHd/L8FzyMyzp8S+hBlI5K4wh2muQbzeIUbQksDrF1iGe"
    b"7KLbDFZPiI1p/dgZHqmyD4ikmmAqFOVMic5TeGK1Jt057fMm/xMSBeMn16GiuoS5tW1xn4FVksln9ppTSfxvYA6YM3Lj4oh6"
    b"0bzwZgv6csCLG+r60dKS676emQ0r/2W4s+1qt71f7pYX7eXfmAXvH3FEUEUSdNa+eyEN/ynuMZFU8cSE0D88PS3E4H2zN5y/"
    b"n6ubKr/C4JnFlR/Fok5t7GTKbG8HT6XlhfGpSNsUFhGkPKBUE+FiEjE8CFTbDeIREQF6pzfMCznaoFqjXbS3Dy2E812tt4uF"
    b"U1lQPSRYHlyCKQ9i42amqXkfT4tDYILrj+4JKvWMu8V1KveHdseqpM5NguWr/BvG8eCVd7qyVVxbd9e+dB1quQ+wtZYwwTBU"
    b"Teb62HONxoUgDkyoXgJIW+aACeVLADnjLi4iQUWlmhWVgN9sHjYomupX7kg69ywqIyE0qapQP1VYKqkLlVapKBTG8+/v66m5"
    b"76aDBDiXP7AFW0T4ogQjYwJJ7nme7WpsCBUmVC8ABCFhcoEJUDFaSfX8WDazpqAFHETObJQ5MZftxRoO3S6MTCqpnQMTXmJX"
    b"eqdkSRSQes7JRhkkKgWB72lhYy1lrTHGmBJg8Psk0bUtv2oLMrkUrusjskjxpPCTAgT5QkdCEV5R2G4rOrWgb1v3apwrV/0t"
    b"VEpRgYgC3SMgvMg9cjoUrbaAA8ZqVF3jiz7Hv5jC7iF1qu0t120Ki5yRMnQ00FXbcY2Pp2bYwdcXtLBGGsLm+tiwqOXlA1c0"
    b"ryipblISh6MmGM+wOZVtvoQqc0B1hvIlNoc+EUUfnZ1auWM1vm5JNb6SZCMQDpJDxcbnn6zLDSAE/Ww7WBHBGROCPgQ1p8b6"
    b"oZ9HetYq6lmjeZQvMNfC9oOvqLlWsELhNW8WfqWy7XJl5rhabu/W8SYDRUVMt4Sgn00eRVn8ZDWlW81nB1JWX8SE+iWANF06"
    b"/UJL58JCqmTDpjpW/s1PGZ4Sldf3Rn6e0tFkChjMJ4ggywA4ngcC2R6jImizQZYtj1TRKUZcpPXT7J9ptKAS1/NsXWXFkYpU"
    b"7lP8ztlmnlee7Pjd+mEsejtnzyp6Kq21AzeFqUe3absy63m7JC0+szfv3vAITv2qSBk/lZjU1LCK5AeEgSkVDV2tSPIsPRNe"
    b"Y1muizzKrSsq2moLEUCLTMxkkKqGuAm3QfwcGtcYJchxevaTBt6khiBps+81RorHjuEWjSI70TYgaQvBontgINsxYiOCi/l6"
    b"rJXUtEtOgM+u4MSBfGNLzDkTwCU8ZePE78ZSEfyUC7J9RZ8Vw+7egSYKMbMDHR0TJK1lguWspZGtbMItxCVAyo15lS+WtxDA"
    b"ZgS+ZWB4qKjmiQgiXNZnYoiFSx9ABJVEg1MN/0/ZeIKc+XyYWPbN+8z8DTs9RbiUC31scn4tf9t03l5dr50huTMLfNkXoUii"
    b"4Z2zJX0qeewtXB6+hpT99qpI/XxyK+d+qYhQjgnqEXrW4elCyTSxwAQtSBm8OhZ41E6dS34shkoN7Trbu0SAXZ+eYv/C8HUb"
    b"NYEUIFxiBBLuaDYTryvMdLsFHpegiklN9JMEZEHzHaKNd8ImwxgD9rUmGkla1Xx96MWtqcZTP1Xj4c4NHrgiSJBxk5zJUbl9"
    b"NfViIIK2r7x89mkpeipUbwvgoKaACNs0sui7RU7dI82RXPN4JcUr+9jd4wT0IGs7hSgjiEVCUBd0PS+6zT+GjFD3agTlmTCA"
    b"xofehYwnRKjxnoXpQ3joijAOF9Iiipz3JIwCoO0o5UquX+7X2Tf3n5Z59tG6wlKARU7mEtQNrw/2K41kLaAhRUUwwOXE23KZ"
    b"SKbshC7kaQqU3LE6JgWm23utpvZeKSByGurYaYgVVzxU1dgf1NaVwYSg8nQdVLkdKq2bo32xzh7avSvFz4OQNWvCGKN6fks0"
    b"FqjIw2NeHAIKH6s2+wAS+pBxkZ2c8+ehF81r0va15iHNDm67XTYWhzliaOl8t+LwEZjnGUFDFxQrcl8fUXYWjykiIIVOMCFb"
    b"ELjb3qx3Nj/CMKHWMKEUBObaLitG0Il8/X32xmXvoeKvfDJRTSrxYEJQiSdqBv+3D+nwF+5dd8lRmCCT0tCzido16U2DCRGR"
    b"DCU0oXZpkfSZGgU0iQUmQLS9fsKivu0rhDKCrSuCTAhJwTYQMVFwzxk/NXgdahrDVDzv7k2z9fevoaZ2VFGvoAX8ar+PU6y4"
    b"wtV668eZk/1sqCUXEYStLcuqvX1fC1jXP247m7Jz99tP+6DyKR6UzMnWfBVitmHkm/fmUc0+b8cuW9L1llzveVAnZSACtLyb"
    b"Y6Sejig/fG0ve0PDqXm50zM6TmUBUVXHoSzgjS0LCJz6vd1Dlyog+G9xiSmIEHkVwvixFenIEpUWG2RaQ3OGZGxzVIQ8JMoF"
    b"9Ymm0p183kVDGm9g4Fwu1Cxb4tps56XHDTbtpVlzsM7QUkwNtXY1B6xdzwjo4rsb0lMtIYgbEeOt7dtp77ozlq+3KFx0NCjG"
    b"FJqG5i3jyULYqtSHLeidrdxjTtAQr/sAqWf9z2baRiyALKU2PX2Rk/UWtnNq0ciEycQL5JyazibmKShrdZGyNEJiyrcbw1dG"
    b"Hcsc2265M0d1l+mmzs7MAlco5W5KfxE5CZHEhKJcVLMiJFOmGZqBjyGsSw4RQmcgsWfgYtNjjOQaxFTDk8BWvHShPbCTv18u"
    b"XcqEWR4I/0l9DPCjnKTUSD5GVHu1b8ZqnKvfH7pbHkTSGcuwTjqRfIKEUH70vukgeSkLwoLQ6GPNrsxmbv59/bcuNb6k4+vQ"
    b"chK4yVbEU8YDOAk7Jw+kKPmn/q3HSIa0g213YwSNQFfF48oASPMPr5llO76M0H31cudeI6/GsrVt8Ig13fnaGn350FInk57B"
    b"yWpRkgFT2eUsVnMNAyr6BapaVDNkjZF19f5wysBETtyDghYoLBNOii9+sTdzaJO+ze72G/M2GbF0zBrd+gyM4gm8k9Z7ONM6"
    b"NPPauphMTBARY0Bc4KVpqb0AzKMJeFcwwabGHnHNzOkM3NFkxJxAqLRM/agqjhgB6u/kpHeYjE0q9rB148N2kr378osfzrL3"
    b"X1enPJykWyahiyOZ4Pv99r697KDaweBkBUsUVBp0zs7+98egRA7GsFWTdO3VmO1tUjbERKeQlCBINtj+sDnqyhefjZZCXYxk"
    b"UE1QdFJj0HkyV9BF5PlqMxkcr56yaVeK58LDlHpzml01TUrNB5+PEQodvFhP8QhHBkeRz8nVQ5k+BmbT3bQHhCbXKQMTVBjI"
    b"z8eqHGINymoRtNqqKvh3YjwAfjXZD8raEfitUeQJhqBmQeoiPJlxa6vEI4LrFxVZLOnJc6SQzU/x/dZEHnL5muXjnoXz4pVR"
    b"oA+/DlTIgzxUe2leNsiTfALeOutd0kRJiVt4v4MqkY7Zug4qabnJmUgxQdIGfQetySCm9QXlo+ZrUVAhFxcfrEm9+qe7BwkA"
    b"RSySWUegy4+XzlVtc5cuzHIlOJri2EzPJ0W5kQEpwkEGeCS7LUgUFSboKuAg/vPhee1SMvxdfHouDwMT0q/j4kNfQPyeKSAu"
    b"aCEzQigX5SPN1rFYDDJ4TdBs8YaXZiOC+D+FIKdF6UMvzb9l8Rk3tTNdm6cnmLkgheAxQSVcRxDAeOiIZifT4nifccpNvfeZ"
    b"I4JOW5u/N6/E5XI3mK1QTKgLeM2VjQ/ozbXknKH6NtaNRQyJyWW3+l+PATmw7aVl3kMEkmdQW2OD2qvMbNQWumPA3x+ogZab"
    b"0yhRzxeP0IRVeZpYOZPQI9+GHvm7OKpTi3xUG5vSlAlYqHI8xBdAKMratlcYjshd34d06BDyqdFeuNgExHUk8n+Y/ZIoAqNY"
    b"6BJ/k2/nlXqSZCbR/9Z8FHWtYxyIuJPUekTmflBW8k88quSi8OiNiwzFoyPzbR8tTOK6+z4w/DycYwERAttOc3S5pfdeDpg3"
    b"uGt47RNkGKzcMAVdfBv8ENbjVXBgp9grTpI2k2v4OVqxq6/2Zmtyh4VlhSRt/zAh8NY0MWORH2TxX5f397dJEIVBdOyOx9/v"
    b"ISolrGOJEXSAQFl9Q1IJeoQ3Axc5NIuSLpWVjpF82sS7pZCyMPHZKGqiRwRwa6GYvOZJbaLw4LDjivSHxQlWDfF2jEab2+XF"
    b"VLW275JkJdQhG0NJwvAUSgkqF5hgXXgE+bGxh/7IlbWqKJI/ge1gTdwo6nd+HBz4dzwMXssqSOBtojX1ubeszwDYdIZH/vbQ"
    b"2UJC5g+WF3bRT/kvcbqGSuoaTaIo/dUQ4LH1+sagJqq3WP9QVDtQtCWPZrGP1Q0UNXYrWoK84jnkZC0bIiC5NWzobjahGtDE"
    b"C0eiC//QbSC95jZq8VGoOFm1wATL1vhD2o7lF8cD9N03P2RgfVhZ4wIzNXi80NRcENQsvs87AZ1d39bDd/6Db97nJT9dSRgP"
    b"vHa00Pjj3h5FX1BFLIX8UXSPj/MruijWT7LXFxB3PEzTy5zyGpn6EO5RVeR5UgffO1hS0vDnk+zLd199817n5icj9O9XBqyX"
    b"Wi7/3SYk7f65MbeEf01c0gUh1LgqUUMrhcabin7zXuUpHEVxNC311IQlSc0h2tudfPNDUZCwC6FRKLUZSiPpWJAWBsPwyusr"
    b"EJkID+KMUJhAXGcvgSHylNh65KuXhpKscvVkqIbOqmGUCl/8GgU8bH06AaYJkaiiKbKbuw5a9HS+Z1CTN9YnWENeUcegdaT5"
    b"oLngl91tZ2V+cDbhe62pXQ0RwNVVHZQyPc8qaDYn39x/KppT4uvU9FHTgbOVB/rgtE8ozmd08e2oxx+EakC0xARwAdQzZPNR"
    b"5IR8jOVqHzitEVLRuBcGEUL5+dFnsaSrVdKYtHzGw/I6/bCUpEEeJqTv1tHFfvHgIIrQ6kH0vR6vV5KNQ5fhWx5KkNUDO1LN"
    b"n4jYszwGEHxzH4QQlFQNRARx4JhvfDurOdxZLk5TAHC4EQFYRTVD6vcWzlUR+gdqqs0hlrb3QEk8JiDW8VriW05LpBVDRUVa"
    b"sAlUFgP6e/DX6Quv2q/1fK+cvOh63bYX7fIX5+f/fbW8W/PATrjBBBAnOJ3tC0jd6mDwPouLH7qERjOYYFvdsVeKJMw7ed5y"
    b"ihSIygmIzlNCfagYcT11bm/BZD1wRVIi9N2kyozh375OU5EKcYKWLeC1yDftsMbEfFVRG3xFFcRZNhjPhxJznFT0KaYoiR2c"
    b"8+k1PepWdz8swttNQKK7IZy7CfgvfEWDt6qgmezzrpJ7n2ghBH3I+NxbnvuqNQbQsNjlw5rFKXJyjlySvspTKzfFCY79Ptm7"
    b"1DvmUGY8eBl1wV8mr+mduTK2GzIUmp6mcDaJeVMlfz/SraKvYkW8K9UBwW+7v3eOk/ghKApyiN2LGBdlNbRygNFeZW/a+/aV"
    b"L0rCYdsstyyO865XxDP3FIGIOwj0WhbDtRT8Nm3HZuQXfbmtMy+bmLmrbmBMELRfTnMwCdsD4o4evamQawSlcVNAPzCN1ONs"
    b"2LUaJczACKwivkNui+CeFu6mhvcUzYWm6GNCQbPDmqBI8hlfxw7tTk0L7gaJ+mR34jEWQfvP5Sa72IOfb7D72lSK3caIErcf"
    b"k7OFFcSJ+8947DFSTZDAN5XPPiPfxs9IjTry4BUt+5slj1jRZJATTZDGBBF6OUgiyPUBJ9SUEcLDkg2rwuyiJto8cqwEZAX1"
    b"FIKkCBFPXro8j7OGCf7wOwkoyJbWR+k1TrNe3+ean43Njxbp/OjGL83kWUJSo5LPb/pCDelRYx1/BE1/FjXtaVkyh4o5wYns"
    b"ewwGXU8RAYxEctYcXLLa1jCby2V7mwIReEZWM0pIPdNjNway/BS97b2KjwlqoY50nLODKzq4qg4KM9/HhJmaBoDj/S0Ys6k2"
    b"ClW7ueuyV4OMZHU2qJK3zlaGJf4TpFzwhlnl0RWp6KO1x/24bKFfFbLV1SRsmhDqhZx52LDhzs55GZlzBMTIBnXK/RRJW4VE"
    b"tYI/ZopeHHXQeHGci7Ym4cU+wbZ6qvQMO8ZU4/Dkm/ucxsQImtuMCYoGYDbz0vld0PY5ib8RU7iNLbmECY4XT8+m4f5BkozL"
    b"Wv76i/+OgiFds5rsg/L9kcHgPkHYms6KR5ukgG2XWfnDR/FkAX9UewB8Qhm2STI4Xi7CyCGcEebKus1dL+L1lJPALWJJ8eoB"
    b"r/Dxovbo4VhE/NkYQgoyJUXCqmHlouVSwkbHKRxyHiqoNYhKbMPK9Ukj5xEzna0h13cexK4CjENOgi1yo8l0UKjDmG953aev"
    b"XghcKJp8Np2HrLDBEZ+A7f7CMLDdfjk2/iUH4X5t/vbvqWNQwaOKCUKjnn3TFj1lj6wphBB0Yu18M8xFYHVJjeyKfuAoJ3KQ"
    b"p5TfWNHMO791IncWbGFOn9AEav5xC/eeORQN+BAxAcq9HMRJeArepNAkQgN5yMgo1Zxp+VJcdoKYhWv4YzbXsqv2pv11uepO"
    b"+dPSkNV1T5bUZHlxUZV23FUrZ/v32Gwk2tWfojzYRX9gAs1cPWr2rdXf16DlDpMeo+r42bvYQEwo5p6tA5/hb8PBryhqeq/K"
    b"GQfvWT9C0aVQ4J2t+asdF10+zctT9tC7MTHBBbnPR0m/hBDToQiCWVz1nACKrpMmbrd/wW6VdLeqPqtXpOdppuY3Fk0CoBfY"
    b"hVVqPP6jvcB4YMIKnDdJEaiIVe0DZ1WLCJeuNwRZsRK3HycwswyReERJN0UTo6qBOMrIFMsP9RFqeg5COy45jddTvOT1Znkz"
    b"RYXGouy8kaH8KlpA4dKiax7Kt7K6sHvQClFA/hCHz85QSCKqCdkX0E7sW7Q860n2A1dmxJVntSBZ8aGvoNM38zxlDpSQdD2k"
    b"c2qw3yW9YkFBdz64I9k394q4ks3g41NtC95hgs3YZBFn9+Y7i2YnYSjgetLX1aAfQc1jMw0ZZwWO+kA2K90nSCsnNaxSaPb/"
    b"OoyBhM7nlx+hQAmEPv4syDlH40s8VW27b5qdkc9/0KWv85DttfFmpWZ1uO/IBXbNM4pPC/sNg53EFkwqsv3tbtPet9ttkMuK"
    b"v0HKBSZAqELifX7tl5Afa/xD7S01Ft7KE4faKkGYQI3Wo0apYgkHiUomeFhygEOrcgTHSwJfjwWTUPGejAN0nBkRihcGJOen"
    b"j047Rjc3Z8QMDce245eypjfSxl9XnNAsoYT8rts8OJVgYgVe8Pz5NyT3Gpdp9VvFY2Cyxk0QAhXwBmfd44M+vmWhagIlSLqU"
    b"gXpnFm4HnWq46hxG9trfLa+W1/tL63s+GaMbx+pmp+zKOwc3JtBkgRfgTH0WHiIoHZwsbFL40wdnYVz1lSH+9KfzP/3pTykM"
    b"FcHgmd+URJjuLuEPKckNKWTshrzwHmqr90tfSLQp2QkFwqzjlX2+u1W3AdGxnTpBjpu6gUyei+7Wq/W19R8CTzA+u5v/beAR"
    b"Q44fvA3/sk+z6gd5LvNFrYj0c8BO8YVvp+B2yEy6IaugGux9D7jKVGmYGLbo0OSUD6+QOGin5XNT/fEoRyxcOSbNCOkSpIib"
    b"5X/0leGy9u7+1jwGICke6E1xFueTwsY7YoLQM3WgyR0d9Uso5BgwcgoiFBK78+NqT8zziccBc5jynQV5saiK6MAw7sfl1ea3"
    b"/S30BH747RZqZWc3G3jdvHbrUzAYD+zONyLIiEEsCHeUEPH47XALfQfZJ5nXMBYVOjG37z0UebSVH793N4PUWcRfIiKfNse5"
    b"0IvfU15VvJo9GVsTMNVg93nMfB1IMkxUHB6Z7HUfRDh/Yt0Qi9s3/h1b1WUf15vlr4YRmUnbGQv+M6zlhhAO2+tTE07spWNA"
    b"apYY7GdG867xYDC8orS605zRuVtf05WKitQxS5FThE+iBiOr+/axc6fgMhr1X0VcdphAewsxkubVXGETozUUrQjkPK6SbKr6"
    b"58X68vKjEW9adpUh+KNaYIIi2Y0EXOpnBFeagGud4jUxu6OzqnCmR+U7HfCBKoogNuDZ5Gnli7YSw4qgqznP61F0+1Tdza/y"
    b"/j52hB2IT5A2MW/eC/Pos+xQMAGSPQoW1pOlpm4Uf3ZhcGFeLhk5J1Aq3M6jQj1s9ZjeSiY+FRznc6EsmKAlzlv3oaMdUVLh"
    b"hXhoSbFU5I4wZY/fj96aHwtFPDXKVwVyDKJtaz7FX42Ys9UzSw33omUn1luYkTQGWTqooDO+/e9dJklv4xrlDPZdJtiavsKI"
    b"kH5bUHuR6aC+cW1TnCjIwzlXuiZe7tRR3Q0pVVOU3ZRdHbT884duwNGBCVosVJkw6t3/sc362XkK3Wr94J1Sr3mVuSNjZUnm"
    b"K3qPrybGDMnx2iP7nQQD+wRr0W3yGRLVOns3BHYM7aXf7420HNQcxXgFxStIhV2icyXT/sAQ9slkCIP0BAVlikjKuRFVPnxF"
    b"P0TQJZbJd6V/TKY8qTP7jpz/5b/2gVvoLcEDa4JEa0USpBSn/SN8QDS12iACrUHNOVy9/kJ9CR+00lfj0VpvEudJ0/OkIwK6"
    b"z9qH0rV+saehPGrMn5fGOsiG/jTOt7e5vWMNbmhgjZH6OpYJt+sC+rhl5kRcLy/2W35oZ9NHBKWTTsk3XskEMzTM5Rd2fCEJ"
    b"KxHusZX8p4tBRTZnwqyQ36mQxo7mJVF0PQLEEUN5GpES+6eEHJwwBZX/+8vkx8XQyKcS+UbUAhNkExyGaLUkVKHLpnyslvfr"
    b"26ncT87P2qlZiCBCc++sAHxAt5ntyIXBAwNXKYl8XqgXRwa5XxBkKZIilVoMNVR+FhDAsbxauicymnqMh1b4UImgyxwxdR/q"
    b"puzsPOuMQ9T0GOtYROAEmJTkDsI5ix8mqPywkbNd2xCcjQ2CwfFrZDEr5AI3VwQRIHStZLHiTtP+9DC+Uwipb28voYNBIL5W"
    b"vkscFGdEAPFGsrbDyOHt83BA/oLYhLV596/37tk6z0GKtUad9pT9it6RUpEYt7gNRk/RILZbEjuqsKEGmOCKj6F1Rp0s3vcy"
    b"21/3QU+kvPYHgue9RmEl4HMgMebJqJl2lPTHopfRfoIYRmBcK7WpY2APqGw1iVnBBJ2H9urIO3IypFiekmjmxn+mgGE3xGKL"
    b"t7wgT/mfJuXl87GzlJUa8j/9yQi8tqnUWyPRUxGioTbrBrG2ZiFlg4EPOtS2y1vPq2ZdDdnJd5wvjc7TJ1gtqtBk5qg29OuH"
    b"peOlyWE1Wc8gJqFg+iJjBTtPgUgKonBONMVA5Q1Gmf19X92/lzc8eR2D1QjMFWVSGI0zKPaph6m5mO8iw1sujCfzCO8tBtEE"
    b"xIh8suZX7GizFRpc5gSNFiUmaMKb1dSgTfATqugJcEnZBCII2FhDC9MdE6aBP7giw9t8x9QM3gby47niEWooHOYTbAIlvf5P"
    b"3PaGrFKfCZnciG9HBeyLv3a9Pp+aSPOZkoSRQZJ6cOOnxgFT1UlSCI60EADtXfSaOpqDpJzTXLia5Vvgp8VAZsxPg0E1HbTQ"
    b"wUp5HnIVKxIFGgIIsD3KXXzJnKWcLFl4PxiwSS3euW68fnozhyjJK+dSEoPz/KTTBgHq6NJA+LhYkFlFNa5+TiBHlanxFZ5E"
    b"WGL3+fZIwXOMwaDMn3jWFdNUCNBhKtWzzYi+AYagJaqRiCf0+pDqxMxK2F5zmCCsgQsheQli38baFcWyBDlEW+/SZ0q2CATW"
    b"moqwmPD8RNUi9zUTSKxEBBAGkPBbJC2FIHWQLE/UjDf3QyisW90naNKdNjaziLnwKt7OgJlk5XR4kuSX5FDXxxxMf+g+Jw0R"
    b"KirNJfOl+2pEfXfMC3MRnUrh5U574/ft0BEhCH0sDmVoH4VYUEQr7auG543Q96/L1nvQLT60q7+5U/MwBYY7v5rnYRh/x20q"
    b"PDMF+gpXBq9Jyea2tNn3o2P6C8gc71WPr5d3S2g/TiovYAB8fPsK87w2AJ4hVM5qSKdcZ2OiZVjeykeQFNK1zUoe3ftu42KA"
    b"plLs0RbLOXGP+gR7MauU9uR3ZVt1v/QpDBD+5KrUQepju0stp3IZdjQFLPkCTu/S5PyKF+X3BhbOFJT7/sWiwjX+DNJgs6BN"
    b"zSP9MAra/sIjFNaOUemUNtLS3rO2jDhERJi1zE4y33KcnRLbsX8f0HcU6DsgLpn03CGTDOozGOTd/mJN+MBQWfzMlnY9xWyh"
    b"IGIZJhQFbmIUF5n8jLubzdKcX3a1+wuBCJE7GAUxApnKvXgfQzAzMq+kzHk82zgOE6SehzemHBlgsD5P8UT+eBoCGDEBhNmE"
    b"oEm6m/ddmvvI1tGunwsrgdau1XlgrvQRS7gNmACCW84KHMd2N8Jjq5yAaVLRKrguvvDm35nA2U3GxTtXzRKj5gsb30bvYVHT"
    b"E9r07m1eNLUlXEDEuOs2N3ZjjVJnnozsv3TdPRrdRUb4BFfqjswqLHhttFFbsWC5WobFeApUaQOsNYgAPR8SMloRcTad5zyC"
    b"gtPlE5zmI1MIE9+/8myUKZTSduAQJJhSiZR4wKEYvnjv7KA3m/V222anKVw437RgRVpIuMaFsVoojJVC0BRB0ygDYjIIy+Ws"
    b"hy6HY4ABKcRFEBuEaM94UxwQoIPHZb0xQEYQHOoTvuqTL11EoA0INLTxR/LU4DWtyBIAC0vZZfv4z+1Yleaqj5Hz2DKtC4IJ"
    b"QuLCVz5b1vEJ92L12vXg2KnklEDvQgQlcW+FUIxgIyh8GSEomCGSaVLFkxowkcEpmggFgiBh163iBxBE3hgNem+LWXU2YR32"
    b"7T//ZywtpwGBd5UxO2qsrvzJWEULNKKrq7/3+xXHkhRLhUs53ULhXfMp1sTm/ruvGIJRTrkj6XqZoDohOS6SFWMswRSHbhgA"
    b"dBudGxgl0RvgytBS1Qrf98v9Zguu2m0vmXdboiMLEkeMxxek4Nscb9GVEYTuhuSrV1mYfJX6Ah18gXmAZPykXM84Ka+ydiok"
    b"e39b8VcdTLyInYLmWnImgqlrXCirt3f3hnNaHmC/AyIezbP12y1omDy+NWlhQhF6tcLOD2EQFftI9boyBoVaDoXiBduH9tdJ"
    b"4mqtBVXmSYiKQEDomZ65h6mBlQ4HrmaxrcNcCvQkJJn05mvNMuHrY/sQFIIqMILEkZX5S6EJjKb6iA927XISJhXlfa6/a4GK"
    b"eJinpCmfy+VHYq88JIhvED60cOavmpG4o/kPu/VmhaMP3/xQlK/9EowYtCC75uR+qkTwURYuypACoKoNMAlMwL09iMq3vN3f"
    b"GZkNDgMEzdx6dqWsvW9vfA0zQBMUTfQeG07kJyaYj/+8Xa6zj266RQoHBAxJlJfAmv24Fh8BmhP1cY2EUEaMOjzSHYgCpJoi"
    b"1UELBMJLxyJ4r8eGY8vVX7t+ehATF6nJEOA2dN+aWDzJnGfyVXYPf2U5+/ROkjdKovdYLTBBKuaN0gcqjfrDOBcEIkTEtgOq"
    b"DDu6dYERAjSKnu00BKPG6sroClfOUM5ujatF7xNqW32qlLxR04E5Hd01IVvz41e2JRNOhi5JkZ8ibA52CW7c0c0Wqf4bAbJl"
    b"4P2JQDhUlTQIjYo6CYnsE8vWXqRgAOj6KiKCGVKKFCDTYdsrto/tQdI30CjK+6xBII+tpPTSOwIhy80EZ1mCTIXiRipeSY2x"
    b"BcsLyHuO8yoFQSiqlBd8/HpryjBqYW8AzZuJ4QgWb4jzJeG3UvCAYxZcn5tlPUsflG30jfVgRU3VNGtrrtF1sKg6w+40L8XP"
    b"S1FAa0aW+mmKN4dm+0VjAiyhmn3Cvz18whXK9EeTE3lfO1Ec9kBO1W4GD3nH9iTwIeyGYYIWgUsHm/fCwrBUuyh9oyTMARGU"
    b"0cRKX5QQiL1e+T4jK7AQISyCoSIYDMQjMVx7g5LEauKHVHA5UG+GjMQ3YxQtMvYEw5Y0eV1jnLFs+eTpbblenSR5nYBpMqnA"
    b"KyNmGXcvPOPutbNJtncX6y3YRgfL6GlqdSVdXZeAgj6E64NA+oN6bRFSiApPvbZuvlxgSE+C0Xna3+hxSaQGoQKu+CMqeqgi"
    b"OZJHrP+DV46vb02SWPOK3poqFIZFtLuFrQMM+tHavUpB8gteV3Kg69CY+IxzTGQC+R/R2PImJQntK8Rx2z/Z2x/1CaBToVyo"
    b"wDoont96V1JLKPoCWJU6eetiThZajQOPCYpBSYyUUvDHjHp+h1Sr9EGDHQyANDY3iaQ17s0PWdCIN/hwTJB1sFzYKEOivLAk"
    b"RXOYinQOU7AV5gkZepaR/Zhkw8tVS6YhKJTN05D5wQ2Z1sq2x7ixVz8qkIag0qpBJcm5F9W/7LD3hagRAZa3SfEhwn1QCaff"
    b"r8E6jB+9Ux5egaWmKEnOq6wS3PawxWEoD5mChTonCNZcCqXIrKc4bFTXaB2Nvh46hfComjIW58xHTTrnbHe4v0D9PsxuoZEu"
    b"Fem44ROsSV3nWDrE4e6uCNsK57b+XCgeRYQocNxUkcDxu++sNw8dMtpW1FGNCLZyRN7wh8cZ0iF38h5stS2IIDf7IXZ21Ovu"
    b"mOm4EnoVSdYIBMOn6FkVlUSqZA0lcbjKkfcCdyi6q0JSXo2gXFSJeJmJ2TbZHsGlOxcpAVtMiKSwCAfSWMN6ReUIeZizDA/r"
    b"JMQx56H/7ooYGET9IssGXsWSolXE4T1vRtm3UQaJhlbopLuaD5I7e6FtdtS0BtvjD2bCm0uzm6HqhXB1BFdodkX78KbJHXLT"
    b"PgRVO/wBlZVOEEELUnDGm5lfUtZTXibT87svv/jBZu4a4R+mBAUzEhPU9sVHBPPeimKG3Dc+cEU2BV71bplv3kM/ApS56YM4"
    b"jQoRCloPkl44J6NFO0r2HY5FdoZiXd7H+HThgmcqUpwSV1EQbBmhqelD6qGBMfGy1uD0xm40DiRdTCwJ6x5wRFDUNkVhP8Qa"
    b"CCGAmj5yNQlFElHxvchfL5wbBArl7DbL1SUIweFxRMMBl6yRjTfNJUl8qJN1vwWbJfATbh62ByImgMOlSXH86zBt/WYozxXu"
    b"Sk3DL2qkA4VaQ1q6myrjFGeTbJedFOLT/NQm73/6P9+c8t9Q0G8ImwYHEyZlZM0PGyiLMLofesV+M1ZSPYF1yBJf4cyMmFBR"
    b"5e/wrfjcb0TvlZy0G6FT8ALDu1LheT7vAz5H87fvfXbiN1d4Y+P7vnfNFfhl6E3IiCBtPM4sFuQ1d6CHjibVFjRHXOdxC+V1"
    b"0HyaXtKGBp7hXNU6FDPil6fPR3l9bd77X9qNEZ/+cWAmLtQMZ5Fq0jEq9fbjwC+ay+kTBDyGaoa49HquuIQTRcsFJkAtsvxI"
    b"8dmXmBt6nRsS9pQwUcrFVyvzgN8OcziHTpq9S+Lr/a/8PFw8VUPqgCWNoW/J5tMr/OV0hU9+LPRpClzjaUr7NQQdRQOHBQcR"
    b"PwVlWfCAkpx1V2yxyI+ZLj7rJz/WiQmqzwQ+JQoSvzT//s0qtVXQVFxMiBiUn7iEAudYGs6WIy28XNTy6aq9QMmVtuQuCrzX"
    b"JJJfcGn/0yL+mMawzwXK6KRtQZlHdGxT16anUVvRABGgJ3gz4532n4YDGBpviC2WnrL1bge3sxOtzybTBHkmBM0NJYRmMWsm"
    b"ayJrQKGbWyhdZw15vbXvFPfRxEgKHQbXdPkx6mJqhoXrV58TyzwnrOqnAEkKpBWpY4J37PPl1rp+NrbtmRnSSt7d7T+NHH6J"
    b"V6uPd86JSZ4zIx0ln1rBNPt8nV20q0srIxl5/XqT/U8jtxb/1xv2jA4ViUnpxUonbWmDx8Ov+Q7V0IJu6DmJGMUE2g0daTSP"
    b"3UJNbgMIo2IhxDMsclF82jx+pRu6ALY1pqS6+FzbM3zYLWQXd0YsuuyullDUCL7hzafk2RMFSfrHhKDb2Yt/RAmhypgAl6Bi"
    b"5cH7DTQ7MG9He9PdmWfQbL05EubOHSjAizGAVRWk9VRKwPBqYXu9zPp62LGExGB0n1DZY1il4GaEFsfBbFQdAasDxuI7++Zf"
    b"rYJavQuq++gZrjIvr3pI5tvEo0WDyTUUtXE1OTj9KhExCCGDgQSFRy59KPecCXX8Ovp5G6k17S3HiCBq1pT80uwKZUAbOQET"
    b"tEjGQ1yHUt4gKn/Z7i4/gsBc5jyiguqjmKCb53ken7QUgu6RKMKmN4KNJaXWnEgwqUMUJNQNE0RaAFaLEys8nsabMVqudTbU"
    b"+vNdawEKJoBzMIWabrtNh5d0eFtOLzX+7lAFfaSpC9Q+VOI1FBDKjLMDWI2STTkWtEUUJigafimPihdz+8YHjN2xXyLxl1hz"
    b"MTbdyGRWlPmgi9v15doadnVqzjYSDREq3P9YMkGZnobWp41DmQ8bmNY3mOmyv8P/THW7bDAbV+8ezzdYgKCcnvRq3THvxI6t"
    b"fCdQmoTAa1Bbo3bBrLYXJbTt57u14SlGQdimUODdC9ImolPyHj7IADHM9/N3ZZ4aG9QaOnbJHxev3AX4Eafg5OzPfWmNL3wV"
    b"UQbdXWjHlcQlUUHu1uTcErRbISYEltf0yCgq0Q9SY+5Zr1yg9mfAAijmEMnBmjKHmqQkhMcWqptid96xXyHwV+iwNp6cpXW/"
    b"ol7aUFaRpGc3JgS912T8HezA8z3ds6DEBh4V32VXyyMNw2VS6HicuaCJIZggqI9UhikpIFL+u01CCVIP8GCKnpg8MpknhAp4"
    b"g4uCnAxR9K3UxGH2HG0FSE+h8vsYw2lABEENgTIdys4P7pgfIgTamoxF4/a1mdvRoEUK2VzxYXrhV7i9QoSgH+qLf4UzdmGC"
    b"EWSUTnxFLFaORIDwaNCzHhFsRTSeufSnxmbq3y4fNp3zovR5edebLrHRvf6DCBCToeIP9+vpIUJR7qlnT9HOHooUC8NGX/ky"
    b"GkagXyjKgRBBCFL8XEZNEy4e43UfjxH258KDKoqiQ97AyMOTT7gbq9u12c8lPyln7kIEyL4Tccb3aEuTCC1NtOsSJkga3CsP"
    b"Vi8bGm/2hiBYcJxiihEKDFmDNV6TM3a4qs0RNWwImiTw5iA1Lzhhx6pxqylS10CGmUAO892A+fVkgPLqGxCYCsE01iNZx+/u"
    b"3IoDd8zBce2yEJqgGYMyrPlyxHwa1xuaph9ofqcegdIHP2pi0Qqk7+kWXkddkN5FPLlol79MAWg2Tm7VTmEqp+yiuhKi5GPq"
    b"4Gnxjor0SzNe3+5/6ds9X+6ZR/VnqIiP9AWEJisCD4n1ZUpdn9qTdBlVmc0LdL8xLImG2QvUlQykME2CEUR+SNNyj/VYatP9"
    b"00UbXt7uLeQb8DeZqV/DYTBiBAWWeONtB2NZxw7wsSZh2gtN0GZlwZYec75ew5c85ngF39LXH80PsCInKb3B8sR3QRtnMsua"
    b"QBlC+Rzbys3Olqj0CcpmTOhjZJenvqcgLynyEUIlxXK639EEOUE7lPkE52SonxOjIry3cNGPjMr3xjMR9SZt6dUgIBnaZ8gQ"
    b"oqmUhwgu808k7TlDp5lUNzl/1IZy/MYdnH+l3OWa7mCCytkFvsYhWG6NyeAlKsdixipJCktBFE+mlmQq5Nd23AKZ9o5FVhhZ"
    b"9hXGWGQRE6FhE83olu3cj2F5ntRe0nCbknbZoJgHVPqrzfKhM7dC5/zkbEq3oFnIMnHvjut+EgyNCUG9XRlvZxurs93aloT8"
    b"ianovtkChQ0vOxq1bWteRJtIOITdrp0tmkdprFm4JMX8Khbk8+UWDOG75cPaqerbbgPTkdDH72bT3rXWArNz/cHgz1LYks4w"
    b"sqB+5aWgSnIsmClIxy0PSJIHIsb1EDHed0CNO39LEoIqaMs+kUBNlyiKeTdw0ixaRpApqoWuHmOsTuQ9Y8hghloHOxfaWxI9"
    b"7QXNpBXpTFrJtc9whRq+ihX3xUNiHtWX6UuY+MVU0eUeWixHsiFESeqcYIIR5WWVktzHhRrrpPlpBA0PVpLnBWpL2xVLWbmx"
    b"FxTK9U2+Vh5I42Wr+pynF3+pA0xEkKH1mynk4VuK/1cKg5xBW1AIV1VhMIIGSCyK6+uHn07IZdS8qf0xXN41h/VhXEatnGVj"
    b"/9y+w8LlcYWKVUVb7OEc1DzQMDyH5lALkPSfvWzvgQdub5c3bSQnSFSkNAUmiNDaHTNDngXt4qCm/5/ffWHbtyDRBg9P8XQo"
    b"cDyl4Zqo6IOI0iqLhrX9Hu7y3I7PS99I83PbPNOxe+9Atdn5pznVWisaYlSRJy/tHx0vhy8C/ViRQ1sRrRwTRBqkiIMEFt+K"
    b"aqi4Myjw6oLzK5d+GAJYeAzRc5msN7shzr7Ms48QQsSDazrDSJso+fyxtaFdv6JaEO1yyvn+npPBV6SSPyYUSQavZOzot6vd"
    b"Mt7WCo+ND7OwJdFU/uTXBA+pCUYB9uY5EFYPSg0dfL5QCzVrqSb1br01fGKwI70m7b9FjZoLQ9Y4Csa1lcznTAUWaepp3KcI"
    b"Xs2qeOZDOom3Jk2FRUqZ7vuE9v1jBwcBpCmgIuN4UPAR1LR0q+ZRjo78woMXFK3CBdDkjOyRgpiSa6or16Q7j9A8QxX5LEWB"
    b"wmi8OTUYcWvJaz8/sDZqr4XLWaBx1aTWBSaoGWFHU4DvHbj4QR6mWklNRY2ayALUjujX9/ETDz5AaZ/sTd/Q4ggM6B7c8Iu3"
    b"wQrr+t7oqz/FMpxFTZI0MSHytD5tKg1lFE2fbv58GH2OTU1V7ydGGSTQKoKmaPNYymqvuVepa68uOniWODRN56bDJlaSS6Qd"
    b"Q0EvVPbKdUt3lY/GOMYUsEaXydXXTYUyDR1Fvp+Yxa++dz87+RCrzMBx3j5EqyZFO6vjlFl+grZYNSZAsZLy+FgtjpsXFXk7"
    b"irrPMYtKUSKlOkKbXIHSwfHQos/Q4r/eq0fjnI7WdMusTj9cTeKzUrLXMH4LWtpV98v4tKdA8BYAoUrt8OE55MVZrqaMIb3w"
    b"Cc4Yg80UyleczOU316Mv525k1VW3uVmG2q4/puswjwiKtu5QmPn0P/clUVxvucGBR7qgpoAqSKnHlmA1uUWDE5Scg9EnMUFI"
    b"HBmt+IaZbPn2yfWJKzYTpJpA64rotorjb1H7GLUE4yXLS7qGgpSwHA8EVqV9DW8NuaYH1tQG02BCEGGvXkKDwpgC3wBb/aXU"
    b"8Z1N1IVMQWhJIAqaEafiWZhTk8MLkIoPxBViDHwXeluxyPmNfA3Wst9XV8vLzhUXuIHgCHvjJrfn2WiBOZuYytlkA8LfYI4i"
    b"JoAQLRMXfwwI6WuBj8GU/ExtaA2eqdnSJj/ibg4+tMSCOt8EJgQB6SpS5u+JoeFkYhX6BKstU/72shfGuRgwAeTXYs5yv52/"
    b"3IK8TJChFtQs9s6vDLNe/BAeHkbVBMYmZz3zbCQ9PBLS4WRzkAUccRFcn1+fYB5zEqun4nkftvFuL7NdrG/by7G+3P1thwsE"
    b"HAA0DJxeiWjfwmHREmtmK2r4BCfo5wfn4+coHliyCIZgnyDLJP3I5Iv9Np6ajEckJ6zsT5jgnu9i0W2c+28yO2Hr6aynvKDi"
    b"kMtslIxw97jZlfSalrY1R83PzjPzz7L9ELSKoAVV51Skr1LEyP/mh0K+xolNZGD0ZkPBu4K0MqFCl+0UbnNCvao8hzbJls30"
    b"CU1fbTIypWgRGbYwKMVReQQnxzgHXkkjS/qiKgURVJ2IRQbR0/CtLVIT+rZ+LlI4kuJoHUxm/qLFj5vLYMUXqNAvMB2rOGKC"
    b"pCkCFOcRj50z4GOCokFq+EkdpRjI7llejVLEKERIVrcUtiWeT5Bh22GV6Kx520ek2zy2wV4ChTnPbClE+AkVJQPT56TXAutD"
    b"BBGe9pg/kAaO9TEM9J1CQ8M8PUJh2xY2T1tVDs0WS/IJtrY2jo/DPP3o5nz+6BVdyCqsYPCscILCSWoLVaTp22vUDCQeNY+H"
    b"1BijtpXwdMxKoBe26rjZIcMUJyv4GB+6yQp+Mg0Bcs1XqfoTBv98/i6DPCeqOaOBFB1ZkTp1lF+Yzbjvfm2ZyHrSyNkf2jp+"
    b"MUFFtuSZToCLBsKEoE2I4mzHg7XjodvAvt/GX1+MpgmaWciUaWryJRmG1etVfoeQ9b1oeDzbSNMnWAtuFV/M3tx2EdgW0IDk"
    b"jNnQEkkYXVSx6I+zkZBTX1zS/Sj7FD5efA3aZp//xToRBXa5kUFLggL3XqXErXZepd/6U0FsaxgG47qcstTs5uI2PCplqrHC"
    b"zepwpDGVM89VCrKgEwUtp0mJGEzaNbbrewE5ZHg6xaCGMjroLsDGooEpERwxN/ulja/hD2dFHkMIw1fJWZmFXP4y2GL8e3tO"
    b"reRoVPwqAQFq8CVQggjIc5Ecn05DhZKSt1jvN//85DElswgGBm1C94jiMkY9hcpfw5yfY0PXsOnjwV5wjiInoKCPRAReNMfX"
    b"TA0XHqUgZx18NGnxfXaZcp95RXDxDgpxaAfjNdh/TLyQbkxMoAE56oikiANYgmKp2UcyBsa/a0ISEUrIPkPz+aR2SfURRHBi"
    b"NELz80H9VsZfdkE5BTwWCBV4cB3y2siyBY7IV5lhW9vlemUbLV1TT6LOuixRPsn/BkFnLPqyWpJ/cI4LCvIG708pXZMiwV5e"
    b"g7RoxvoVdGdrFjBcpt0blN+czrn5582+nbgOscGtIRZ2uV2vbP5G90t3uYcO2gNrIuuifKUAmAUm1It6jkuENKKjfe69QZ1j"
    b"ABMKHQjtJKYk2u2sL0uMBLcUkJWoS16gNYfacFRg50ZIH4ybm+6nvYvMKRimjiBFTuYW0RGJxy4mtEVtquZYtJfmhF/xc9Z0"
    b"zhpsnoxObJ8ya0HIbE+nwi+1b8/O3VQxq4M4LqO4kLyCXPsvGNwrTWxuBX+vaFs2W4gM/mWk8g8oMy0Y1SfYTJY6569vvBB0"
    b"TSQCTZ8vRAAPj+AhihjEqM2iItcNxpU5SSgkBJDmErBzk8NlTvoqY4JR/Uv+ohOnBYAMl4H1+OLxybzqCGc53nQiaTFqTCj4"
    b"q8cYkUcj7OXYINa/aQfwRNoF9NRFdJUgEEGKZ5ihr5dJVJDZSB0+QYJ7tVApU84bI29A+vzJj+KUncnQ6TBZc3/uTGJJuzIn"
    b"KVyYUEje0W9O3hfQVtA8tiBfp8bFR7pveaQTxicbdmK47La72Rsh4h8t4fTtJUg3VwlQ5wLMaQG2PLUl8UoSJ14nOsPY13v7"
    b"J6fseS9sZA+Zr1gcaxeI5D5ji18QEhYsMSYoW22SdRp+8csl5K076It2c+F8RX1Yk+9hI8NSHG3PTFQkDmTij53fyZqfjMYg"
    b"de9DZifTZ0p2fYh9v6t9OJN3erhp1XRaUT/bI/YwuWkNQXViAufveMbIEFmQWHJZ0LZTmucCk2NxkPwf2sv9mocwq6sQhC1E"
    b"JYsXj4AhH6EjH5EflOH9AtljFaZoPQtJy1RLWlVa5TPiOqYYYlcBYQwma10w2Wc0NgLjKrnABF0sat57MbvGjD+o1RMxgXcw"
    b"vdCOFoLsaCHDaqzcjiZjTciYFQJRNnElf1YQTQ+LdgW8/qXLaZksJsiI3/ypHyFTHyEk+Qiw+GgSWf4ywXIlsvvIBSbYT/E/"
    b"QnMfMaQoXrlK0ZOhqXgVmpNL3/8M0RGIoKiLWB/9BP2oU4iGLfsEYT2dDUF83mnatFdMEHlymiS5LRtqyP7FKcWeqwoym1HW"
    b"BcEpCDDoCAUPfLRpCw+uCVpQV13HyyP0+W5UGfYHkzbOCROg4ndi8O3+wrD13X4o8r0xkjaYNvr65lARdEgm5lBLyLzEBMiF"
    b"Q8qxjj9p0yPmut/27kseiaxe2d+Fgt8rrBWfjGrxKQ4pKGmURIlc/9C5tCYwsah5FCfkVYQ6+erLd2ZB79ar7W4DBlrvyqz/"
    b"9goyqP95l10vt0t3mryX15qVjLJL+/gsr7q273EyhAMYlWBnRGrYOZsYlOBlFb1vVahQ0qU8X+92ZgLZ+023BRbyKvuxfEWS"
    b"2bOz7Nv40XdORERQVK1EiIvepNsb0wYn3NZGz6+27B2rKZu2dZhwcQTN68pO8LlY310MuSoX5uH+/aHDXRMxgNIEkdbVfHnA"
    b"8CL4V+5Ne7EOZQ+bNBmm/+HDL+htkDQhT9PqhMkejWR0TUYP2rVrr/NegeL/+ujP96tu7wz9rrzwQ2tkZFQFjr0HrhGtT7CZ"
    b"FTpnpjd2feu7vZ1NNctphA8aU0oKIsPLFjKURFvNN/ycXLQ9IogquABHNfE8Dk3Ruk+aKQI46E/frR8GPvebi19fgsvK/MKZ"
    b"IFLomKs49NTS+jYBZxFbel0/hxohccsSQS4RsoRIQRF/JQ62jDQCUjajXiv/MeQYy9gx9h2g5xwWLq8heUxr3MQEwxZq/gXx"
    b"AolGB8ZJvH05MasRlJrAmtPdvPyGOydziYLZalKnVT+hCI55OlEAO4ZGIhYogsrseoLhX/YMf8g46Rl9rKwanhN+PN0kC/2I"
    b"g9QXujghB+o0BY7fGlCA60VZz9vb0cA3WI37LW2TgCWZLW0t+8x4qiF4UG48wa1sGkK3/AVkSetr5QfXlCGVnzl36b9i62yF"
    b"NJ9QuXQlwaseES11aiMfRCOUNOIOEYImX3iik9v9Ym0jSalFQGYn0BTUSs1Bn3IMVVDsAvxyx81zKisaZAwHiDV94Wrb+q5M"
    b"QfphBkNJhMSCNpSzNWH4jLegAkXY74ZyZqM8Bh7wnptu/Pxo9gNcxgcmAMtRec58Auq+ctFtBjtPn6eM9JH38YfEZTBgQhGZ"
    b"NRsMG324zrJYmzX+EyAFChEEcRFpLhn8QKgZzyhc7SRMCKL39LzwUc4AMrTz+YW288krEtmECYb7koP9eJ8mGTknUNDUPnFv"
    b"pRddt1xdmk0dZh+JuFcpZI2RC1uQPMkxIgVNJI/gEo4QQeYHLISkiNLPBTXNVdQCWR1hgUQVp1x/7Ex8KrANDiPUCMFWgRJx"
    b"i+OzvFx4NnT5dH5gelMAUnugAkswMJmmjb4/2tR45V+1cJV/it83p6lVvrJtfU+aWWePyW5dm7/t5DyV5rrjaupYeq38LCfD"
    b"1HyCLRwva9ag/DZVZOOEFos5ddViCKJcYAL44vmVnkyS5kiFlWjwxwt8WG1ShRQpK2u8lWQQYY1QpAhRBFmzOXUQeIwyxJBV"
    b"IP0m+IZXi5rHUJpgQKGFmaYxNgKHh9MYrgJOMtv2dzReBe0kfYLzlpXsGurc04B725E50pF39A97ufnbbLsFYYIQgS7xtOAm"
    b"MnxF8CQJgWOs/OM7aTgH3GBP/zyM0kB2RilSC5p8LgOEBhQTgpCT7kSausLTVbzxaPhSQf00QRz83vBjasm2+2VnOOxVLKOZ"
    b"x1I1wQJPN79YrGzBIMCAGKEAQjnDcjnjxaBQhSSTgUDc/PjJcAgF8AJMMCxNJiyVY1f587+cQZFkIsmjoYqcjF3oNC8dqsNl"
    b"b1v333OejxYF4aOuEoVQ8jmXB4snzpSqn2Slfp3SxRCUxptvlbOK35m3B1yI3CQlEWYL2TtgOdv4ZTKEjDX6VCTnFROE5ow+"
    b"zwWJ1R1XGiVlLvz/iXu35jiOK130r9QjEFs2KzMr6zKIEztAirQVIVq0xC1N+K0BNKgeAWioGyBp/8f9H45mHhzeEX7SnJfz"
    b"dPJSl1xf5sqqbkA+EROWtMjJrzMrL+v6rcR6/qlfz3/LrWflnE5EUHEetOeam27gJLhOqr8hpAatwhe0Kr3EObG0arpBX1oD"
    b"TifGHTOb5sjjNGA4+gpMxeNAUo1fQMijycGpCA7TGjXPsPlFqDJ5nk0bgXMZHmbR2Zu5wf3iCdvUPOyB1DYIQQXm2RSVanOu"
    b"nSlAZADNMcxwzjSExoRgeWKgrBtrkX+wCQuyIu+JvTSrBd65BWoAPgstIWo0J4EIdGfNYrHMRTeGmfx+ueq7rg5eCErnHOI0"
    b"riqICEQU0Z83jXqFN/x+Xh+lI9cEqrVegapdhoW69QyUqmFWVR29RAFh9OIkUPr7hYAJ2c5zinl86uC2fH27cQ4d23JodBq/"
    b"3+D41lvUQraFqJ53Fj7vgQhUDS0o9bLavrK0dXdMnV9LNGCy6cTQhEBknJSh/2lVfD8lIv9QZfJyKGqNqOVzL6efSihwXstK"
    b"5+y68T5875iqnIpss2T4FfS0ji3hNyxjcyUdnnk1VsIqHsF77InANq/IfqPEaf1UBb17L7fmu7iEh7HSoljd/7ovzCayn+6L"
    b"4qN1qt25qNXYQOAUPm/6JvP6bSioetqr9D4Ol/1hXHafnGS2r85s3wpOjFUF6ygPcMrlkWOB14fVR3PST95uLRU9mdeL8WVA"
    b"LNUBln2RxNKHwb4G14P2ILkshIJ6rBEuFCToDGeUikVtcQCzQkwNXJ1PP6iekoqglGVGoU/pnlkApztTQSKeCRW/454c++1d"
    b"AV/vLbMrHcUVFVjDGVQXnmVw5VIsrx/35ntsLFDAnltwR6HFo+BKK/Xz6EsvGG2pjxQTQaUiTffZVjYFh4TyGX2ep8fn51e1"
    b"sKplu8iAmE3YDm2LQKsvXnCTR/XA12jlNOJ3m7vLH3+3vb72AWuGh5mg9GQkVJDNNpA9x5T9iNe9W+miYu9s34mNClRsk2Wp"
    b"LIqTt65u7zSHUlEUFRe0HXQGM0A6BloS0j/Q1iMQCjGrKPMFDt135sW/3DzE8XSMKI4qw8hkgO7gjsSMzDJHgsUlFLlobUfy"
    b"/SlMYyfcZr3O+8J/1Dekhs3+PfotOwhOUkFUS4ab39wkAyHUqnh30x+AmKamQz2/Ax96VS5wCvs2Hy+GXGC4uDpU7InAegLU"
    b"klCNax51tXbtZ7ePhblOev3P2HebW7czto82oHji+jjcubJEX1J+ym4VTzFIBXqukmL4hpbUMCQrCygwPkl2oX3hNRWkPK8p"
    b"la2YlLaRem604Cc+a/Mf3Hxr2Ew2h0yd1QucQPti9moIf1hwp4f3RYdkHERgN7XKXerj0ufjrh0wfFBBRKqbmrBaOmdHOhI9"
    b"mPRHSLiQpExl3YSvy76Yo0oio2k6R9Wzp8rcRRTW0PiEa7uWEa84GVaUgKMTb31y8/Suy6SqQxyag6tq2tvEpBMl0N9SgZrz"
    b"+O2Lf5uO7/ruo2U7vXD1PKlekeHgfcv2UODVPDVbDUXaBNrEDfsPp996W9cpuKc8tDO2qcAzhC/JV5k+894tvM3rePT/uY7D"
    b"3QnsCrG1Tc1Ti9a4L4S0N1RubV3RMBWYQ908L0jt2aLIe12etQendEeFAWDkUUzYNHXfL5GtGupvN6rn3bJTqnBKIq45yRPV"
    b"U+Xuz+mj5qxHKrDGantAbeMqVdVIh4S1auZLWBhifw6ixRvD8TV25W+5BTztZYluWvmcS9d5MhdQ3uSSiL5tefxiesFC1Y0O"
    b"KEpAkG2ULfL0nSZ6mj/wmIq883d0LL7j+R9hTJxNbqvNpeIdsB08qxAIZhIkBl3+Lplzi9pPOLbGfaFThcIzFZmj4+wkWZxZ"
    b"+AriTV+eCWg1wOv6ePgPjxvfJ3ZwxPLINa5yfVhOe0LFRgD6JNveGrVN1c3kjnPJbcTRUoR9aSgAfEt313NR6qOpH/TpK/7c"
    b"NHB/er4jzk0S0xv9I9JjBfaEE9hSL5vG5Qx39cXgS4P7KxpKQHW7LJ+raA3RbDmTgFhd182X80aZEg87Wy3/4+okeBU8e7Br"
    b"XOvPxim/qJ5cTECBe37i42/JXadRBzSBVnQuz+Y7wrcQ9qnvt8nvi5PzD4+r3ZUz5UeKguLyR9c92lLg2Q6xu52Nlfi6+NXd"
    b"/t7HrrbFd++q0/geFvis4G/OrIsupw1x5y6+rT1e9vdjNEhgkywq0IlssqdUS2agNUDbrocQvY+bu61Szd3W+8fbzdXmeuN7"
    b"u52M1/LHzc7sRn4H9hzEtD9n7IzkfKupO0OCu1kQ/mihzhowjcLBpzK0R/P9Pm72250FsOntgjD7WuWGCFQF5l6dLB7PpTqR"
    b"h1qF9o61shSUBghF0WY6tkE3eg6r9UODVkx3fo1MBssCaHRU2wlOke1o41sNxQk/zTWSUV8bnfTG8+FdwB5QwAIRCpxWT7td"
    b"1nH/70trgI8VK2P3k5vsrDpcvC61eODmXsJICitVwtIlQMI7Q4e+qmXPlUJtSUG/Dfqs00mpmd5Gvrz0dv3wy42lo3j3p0JL"
    b"KRsh1Rc21eq+b8p3aW7zBzOK+3OhutocsZDrg/4moeFHKrxGat6t/4X9qdSz70lj+sKhJEGSoGzcZJGkjKtt6yMqUUSFN2MF"
    b"9Xr4IcIjcxW6Cf1VyQ3uNYEKnAUiv3WTHKA5DEkx2jiKUKcTbj0Pi2O+WPm64IeAr90+8KE+a2lQHyxvu/lYI1Hn1Xpnf+94"
    b"ps0AP+V+q8L1MIY57ZL5pGujgvZMooJro4N1mRTCOZqMD7YAnpmYT/ahAtWcqYb/CMQb4PlcvhyPCSjVZFwRAXXQxLlOFqmM"
    b"d9WfPL/PW3YqEhEsaWvDfqPIZDWvvNMJbWe1wl5MV1d/df/xhVGkr3y/b0/vBdZkhfcxEsTr3DS/X9jJjo5KN4lvdSpgQ4Z0"
    b"/xH/e9+aRfEgrgiRCswVKZ8XROOCaZs8jxsjXyTlXF5T2PfblY36Ft+urx8/2HsBsr7CmksKXOEvqYA/vE62wvLT3fXtrzAs"
    b"Eo5Y42RrW7slG3ppg4+X0afCt6+ChlpUoDDCU/P9w7D5n7k69/dXF6tL/nYU3rUcTVN1Sx9c86x2Y2iMvqoVpvQTQVXbwkEe"
    b"pHfUBJX46ylC9EUxn+MCPyxUiirs7VSR3HXus4ry/CywVmONyKsae++jSH9k3/8zFIjeicsvhW3kdxUT7lmvoGY/rR+XCkSZ"
    b"201xh+Pt/e91eRiCXq6rFSe+lQO3a2xqv4LxbVKy4sc/lKySDl7hbHR2vUKyyrALNTYWFRqa6VBB/qPQxbIhU7pcdCgJY1tP"
    b"W/2My6WBSCAUyN7Vpjgl9pUZ52I3OLXWjkV/9989jT5qVTgwCCrK81knbf99/5at92nKDBizARDZRNMJHkzSV+MX22/nLt1v"
    b"NRy09kkgRHHuzprMi/lxuv+2rnfsUNXxZ86ZrFEf1cANKUGl+fq7ok9rtVcAATS2mzXdtndr18F2TBkkWSjMBkmAK2kDHRl9"
    b"KnLLLwFqfQUQNEVFi4fOckxS34fZn3v+4LbeDCXuCOTz5FSMRPOjW1ar0cDWGAr8hZsxs94bU8iFMV0Yad03DbFp9Jerx73T"
    b"R8z+nbZuyCs5/O0Tcbrw93lmFA16vNILLJBsMhkdkh5+K+jOeNvDtZcOdjDt4ZneQTGIigspmGP5BbeaRcyAPv0xjQUxt0Xf"
    b"HIoIdHx8D3YqM4tQ4SIkutfWTAkQ8KyyF6CvXqWCKvZ5LbeQrYHMPx3CUXxQgdE7O97j5R2tnMerOBnSUm3R4oX3TpxSVY+C"
    b"lYCuY/0oTgQeWZ74XPzB3mWuK88RRwVVeYhqZpXnwU3AaRy+xjVGKf8FE2xxI7l0eUo0VR+SZJ2coSxhhl6Jrg5z1aWHFvCJ"
    b"+tabDT/0dZSdEKlRaSi8SLwaqsrnNXIIIH0ZBr33gGUrfvR/ih4wbBZABRG9PNHZvp4aia8+PNrFPBktnqlt75Xr3IuhLqRM"
    b"p4LETXlMaRId1F0ZmChVZb0rnjg9zh9JXcs1BosiEnHNO42tgnOz2t26DzYFrXfb68e7q77Z8pa4akNljqJ3iN6l/EhPjWB+"
    b"u7bXTsx3KWpUBGrQaPB5+tf8Ek1/ieqJ9J7wUDLnqPf5IOVoXc7eRNviqz++/cJM16gBt5ZMbHO3udx4vx0DZq+95owKtIC2"
    b"5emXKTxI/8CDROAatK+RhjF6CMMKP5ptePdr8e/wmRrMNm0wFTSjosUZSH2oKluVGSjHFKwCdMsWUOYUxBSFHz9+RWfn1Ipc"
    b"nCdmjB9zDjMgNYDYBixNbhLePXFrFdvQcUF12waDQE026fTIG7tBi7fBazUfeiMhhPOdMVKZEEI0LqXhUmcdZ4walPvt4yW9"
    b"jgk98MAjWdjGtv/lHQ3GajrNGOBIrCiamWj5Ue22olFh1jp31izW5rN5Cj1l6tjP8H7ooOALB0mR1iehiy+K9cfNQ19cZOTu"
    b"n7cFvqvD97m8W9Ffau10dUYFUj37gggXmhYNlKCLSuSOztuRbA+cfuPHH9wvp9RKJV6AiFKKMkBV9kLPXBKDtehyPlyhffHn"
    b"oTUHs+ljHEdN2bWz0abQPH3z5duBo2JsqaqKP5oH7NedW24OvYY9bgX1WX1QWkCOEdvlEJlndONbEe1sACzzcxo4C9YUO8D1"
    b"fuL9Iq//9Jev/nQ+fOzAdqADt4Bk3utndcLTwSVB8/RF7SInfLJjlGgwYNEsD1gMLklmcXwaGhXI8qx5crIIjkgFM1/64PVv"
    b"CVG0XW4i0GdHZL8kY0fIdSRayCmp9ZxqQYlEb7nL7JSdYe35L8Gaq7I60zNBe/2AcgfFdk4yRTKVH9mid7rFZDluNetc5oI9"
    b"Sf438Hidyzml/EEK6kTSi2j9So6K5MPtejkTLIWiq+jLPHJKad9F3ug0tmk80UNbLA5pMb1ZLxs3syPYqXhWIIEEPrmpxAkU"
    b"u+1HsKxbTGlpwcmbc2wT88A8VOu/r5zyM/RtuGVIeARy7ghkWclNK2CMjpO7HC43wxp3g+MyO8DR6V7CL796/d3rryMeADqu"
    b"QCDZZl+mJ9zDvWe1zbIHssH7B5LAzt7B1mUqz6jAtrEWS257muwaeMgdZ1Vhdeqr1WlfwbO+LR7326Ju7IsQugwpNp1x1xtP"
    b"S1/+voKh+aJ4Zzetdbs4Dqmd1THt39kYhQsCTYTRhB5/WfLOes1Pf/Bbn793x2YiQN/ugyxCo+lvtrtTbjHsG9+cUYEuI6Xr"
    b"gB/DQ0m4IjxJSj4joWe0mQgH6anpiN/XLCIRiPYZJ9IB7QoVRJ0NDk/lJy9gVHxPBJa/uZ1H+7BbfdzYTbGJGs3JEtpOyDJK"
    b"gwgBmrxze+j2xYO4knMqsN65koIkcitWhUGz5bJbJKiho7lLi1SA6+eeg8uaowKNVbFNHCXvn21HqhrEO8bALrmaZRmVlIFT"
    b"DPEYbr/RNfutK97g5pTCQO9vc5S/CgaVgBIliTaJPRxG0eAzWS/34GYJ672MuvKADVoBuYGfohtwnTVMsGNqDW/f1DGPwZj4"
    b"xtIXggdtcZVbSw5JSS+bMHGk4tNjTozJbubvuB5svkWvn9kfc2l/3im7n1rrxKUCXYGzqJmcRas7s61uNrQnqPUYbMfwQ4JH"
    b"X5bgrqMChZ39GuKdSqXEx51OgyGtZlufUYEtnM18z8Bz/GIIPLPDS08VSlIlqjPdsTt3YSc7ZsmEgiUTKi6qaBbTo+ZwbCyE"
    b"lI1bdax80omcdsn4h/Y4bk/531F5By6QuGeu1CkJpqfN5Eaufb4H0aul7ScjUzdbTySzNhdan0rjFQF2Y9Tw4qTMgWY2gLcv"
    b"vtvcWIUNQnhhPHwM4hl9/t3r8y/Za6bv11cClWCtmSlb5X1Psp37MsaxwIGyMv45vRJNvNA6XgkIRmRfkkDvCsaVrs8SFSjk"
    b"Xjpwz7JrORD2AQeeSK7lkowTgkOL1M17JKBZUO7Av4mdze75Cd4jHq7x3KbgKlKZAzflxY/fnx4KgRc+KYI2h6KG0Zm200Op"
    b"9c73Jr7anpg9si3+eXe1ufT+gX2xul3tzZI6Osvb9BSFo3GSWImt/rU/QuBKiJTuNlOAm2oCubpb3fz6IYpEUyirXAlSV1XZ"
    b"Bzan4sTVMmVl+0eHVwCF0ThF7Syulof56tX3xZevvzv/+qs//fH8y29IqQQMhCPL+BEc7rFJTwkOnTkXr96+4tdIW386QDSQ"
    b"89IsY1QYrbgcmlWqBfSUbece2+W13+HY7iEKBT6cqeDqIv7FkDdznWi+1/MjDNHb8O/fr28Cps1T9urxniYQgMd/+Kjf9aX0"
    b"v9pS+ut0gT0PUyGM5i7uUOmE3lCZ4WVieMW8C9dHvgveyUAFnuZJMsZfmLfy8Hjh7rLd4wfXejt8UCWpPDDLQgSVc66ruX1J"
    b"amehoT3Zl5KYmtUZFZgh64U34iLuoFN2qu4rgcDM818D7ii7qCCi7DoEfXX3sPloK1xsyXIOVlPYrldRD7ft0wi+BxsVRL3y"
    b"yAY6N/fG6oEaR6LY3NmEAB+wvt6tf378P9Z3maZfAzQN8FrlnBdzFdcZoIYAuRhiJdQzT/Qtg++CKVQwYxVal+Zdcf7lW59E"
    b"e7O5MMd1V5zf9H8l8tbk0aSMvDVH+YTIoIpcB70+Uc9qKaGhGzTacboKv4CVhilFvLzPslMaOHO9t7/hjZRn2CkKMpWpwDab"
    b"gxud0MGNrRJdTZnl0ZC58R1TKMmEVkAs0yzrcR12DgoVQYUPFBE4XzVFm9GiMUjFTU05tZmQ6Ai3IdW/5Mv5RrQKKMaqcoF3"
    b"OXAlMwvpvRUKGrouskbG833he8SET4GCxEcqcK25xHO4khWk4gUCT7xVM0/ObLLyS2jQHY6Me12IOE4/TSjoOJpKvmIvDwVB"
    b"eSpIXPOEDi/gZbdum1VucBtCVlD01cjfYOH8wVEQp9fpadhZ9An+D6vb+1Vx+Z+39sm665P2XvI4New5X/YkM56nOgpe329/"
    b"WhV/3f6UyTgIEVo4SKng8bQn/uzK6WPGDn5/expzKpAlWknA5xmn/SFHQ9DHTLDr6VsuUIE2FnGXt22y7MKyIhea0c6IwL4d"
    b"5cJbqK9/37vror90d6sL8wdbmmsDmBoxayBMbp7E0ygriCUFgqFxsOIv8d3ajPQ3XwG1vtpM8R5zI7qWhbaUfU3ZSdJk+HM/"
    b"xLKnyX/1D/FccBUmkJUzMUz/NCzhOaNjw8dueS1PQWH9h93q8+okyN02m2D76HJL+B3duQuoggyxekEUxRWB+fovdvjek1lF"
    b"PMP85oU2jdKyXizrwgUw5KAKx6cu0TsGp2b31+Kbxwes5H/5F5ZZh/bOC/FctqwkVEbW/KA8TZmFDarr+NX1yiVlmyrPNB+c"
    b"5PSVkzDfZmuVscAmj0CrEpe2PGszWt7b6TD27rfwNHJVExEEFSR80SGmuU0vN54DbfUfj2Yhhz8sRruSdM4iLuIKuhhTgX1Q"
    b"2rSXdVFp2Vvma2qcZIIiCrfs653ZK9/5R3N1vds+fjbvtEtEdPUZOTBruyItFGe69kWnm5717pfLx+3IAO8ZKd3e+jGRCiuR"
    b"tIkKVFYzQPJpS0fIHfkab7I6LrBuMgVem8uP/EmrcdM3cZ+qIxxRFbiSqcASoCaDvbbu+E2+UmJgV3mX1ip8rQAVKORyWrKv"
    b"R/5sUZy47mXen7ovPtg8zr1NZ/SKzym/LfCFFW3Mof2kxZUlzNbWqnfATX7YbNnZyBI2ee8/ye7yJGkVtkySGixrGbHllE+I"
    b"x5y8RDVBY5IVESTuJvA+0cQ3fmhJh3b11FoflJ/CD+/NHY0VePxKvbces7DJ4n5zZ7Tmu83+dss4dMno9l6N+FKqei47i/rH"
    b"hwawu+1HYGGUlPRGEjDhdOQm92JMetVFokcTHYyunJAxI1KzkBU5PJeENoVuY/sGPjNE7fu/AGvugjcnxbgG49QwsPsm2fdm"
    b"zHTqj+FUV8xsqP5Zo0wpmEvfzJUZZXiwJaUk0QSrdcWZLW89c5+jODm/XN+s3cMD4R2sb6cCFafUomk7xe0uV5tHp+jgTVlD"
    b"NngokM6r12YxBkeY47sy72cKpBQvSj26kM25owLRwURa8HkMjb/4bpxkPNsnkwg0Zge3kPE/pdVNmfUGpeRRnFYdCrQV1Jlp"
    b"qMnUHa6s/efi5FNZnRIblw6qSkDxHaBYFM4BTxsiy2nE2pZYUYHdBeRixO+xSjA0fWqhj14wZOP6fROBAa1ZiP6Rj11pPIDt"
    b"T0wE1iXS8ZMQYXEQfHMOxTHCUYESmWkcBdLZ40AFdmPlQBIFyfdD285PMgdVkfn4Pk30SWnTRGsDD0NI9Bx65eioSgGM0Shr"
    b"HiWaj7n3767Wn8PS7qosvkx2tgqBhE2FogLzwQTs7fSDMPWbnzLB4ychHNypL6GgsYdV0br5dk7HWFoDWrwoFvXvDH5P5dpZ"
    b"0h9oi3Tgg+dzKs/HnMr7X/dDXiWH2CJiF7PS4oq8S3BKWGIoZ0G/pPnxLLJn2AoFfXSlBOhprkPPZwO3ub9ZU24HkkxqJv67"
    b"/MSlgKPleyg3mYnTtt7emfZiKoX6H0WKYeXd2OWS6CmUqMaARkQ15fwPSXbbnCARxqpeRKDRRl72ULkpb3cfd9TvToemU3KN"
    b"ymTLf9rJouvpud5OH3bIZx9KSbiF9EkFRODdzeQpTvKqmeEf1naeVkeyR/xqKIWOs3cbNCQbaDGgJX9xDnrFl/8+0Lq6muiH"
    b"aqgYcRRKrBcRiWwibCEXPUNjlsZFaW4zl5Jiw+N25pkF7lzRWIP0/a1ibyfXUPGjdzWTLXRyb9vEF1Ob+NN0n/gXgVczua99"
    b"vJkKoh54bZxKMjmaFiaVNFgU0mSLQlAhG+9p9G+6mtUfWh6t8toe5PXSrKo25e4xBvdq/7Bbry42/aqHvlvJbmtPeUIFUWVo"
    b"O2+J3ye/VzS4S4HHe3csDH14dGGwPhN2v71++LTamf0DO2s6MaeQIU2nIWFePj0uMy+404eeNtHLRodVuH42D07lcA6rGKeD"
    b"V7igkTe3hWK2NznfQxjNQ+YZEIDvATf9HrrADRlNqPLSUeni9TT5+JUCzsrn3CIN3iYuvxgeyZx/YrUtNjvLH3c5xC7ugN9n"
    b"CpIzS+BVEyrQCY1gumb/EFQWvyzuzMzMnwyflj3nvk4aBM//RW1f8fqMCsxZyCgenFH2EqOHLWpRLXQP188NIhGkQpdSG3nD"
    b"V2lvOA9iv0obpvRZhnp+vRZR8NABrdrXQsk59SK1ycp/R5nRM3intcCWZAtWZ1SgqqwfSST8SODhgfFqAuAf5mqhH2m9v9kO"
    b"F+2P293mb5by7cZ3LuNBfYVkC739ZENB53IgtzsbOR4SqjgsjZvaPZ5V1lG2WuQoo4MKuh08MRKv1YXVx7fbj1NS0+4fth2C"
    b"qzHNwakSJqWA2L1NlCf6hTM6xQdj6XirhxL4k5SjHF7TcyBz2lpdZhTltctN2e73cRCQYuKH08gO2jJ1tGF5ty0k1HwhIbJo"
    b"UYEql6vBi3OrKQKdZBt3JcdrZDp+340K+LdRctzoG/tB8jN27nwqECrWwhe+kicJF90UTrTRxDH4TH9G59petshWWbE/I1mR"
    b"PkbowqJ0YvukwK07kKyBN36UnPMPTv1EjIFp/8OxYViSrHe7xytcas+QJfMMWXgP0dunuN4GtOV9XTWZIbFzD8dmPjO7fey4"
    b"5Nbre2yo3BEdvCFpChGqoePIEtm+6nKJk/O9eyn4aThaehBAbi+cwS8cEdaipqX0N9PX3OYrt2dNNeeZzATpX/HTknBpe5tb"
    b"PcuSVaBg9fWtyavyQJJWSQjKSnI9eitazxvRJ963mOisFo0GgianVavlEec8TESjfbQtksepXJV43oqllai/+lbPGxzalku1"
    b"2F1PHWD2v2TN/hZ6jlCB9cjpZzT7W3CbUEHe4DmqZSAAKEBUasZ9koFctKYN3v6N7++YmWUQFnJqhM9PGL/mWFL/qXKaeERv"
    b"iD9A02vPqB0id8w4G3lNWsVlDEAbkmkB0kwra5ZPSn8EdsEj+VoG2QItrtbL3R2jLZMDoZ9Qupc3a/6zu8YsXMMjSbScfR8t"
    b"yTtO3ibCR2PsyAcc2CtLKlS5HVwHaGnli0ZlE/e77aRCl03FXQlbruB87oLvMC5EBBUWtj/HRdIRh0Z3RgWiPmtyiRlPRrRX"
    b"FxH4q0vlY2wq8HtcRX4Pko7aYdFnlyv6JLuwD9huzbWxe/xnlP9HR65hZNdT+PBsE8Z90xH3Dd0YLsqhy2McHd+8s7+TnqQO"
    b"/TZE4Gstn+7noIPSz1J562nJhKLbjgOpcNWS7iFaMziMDS2dOAiNq6X7+oEFEKlApydPKFUOUdKV8024Gv2sS9fg92mdBl0u"
    b"cZrku3DTQTVF6Zxh0x2SceJK3s2n8p4Tm3NinUPrD76h/XYXLOspf5g7d8MTwaxVPflPvgSfNTPf3pIiAt3lEq9yhMIciIIb"
    b"XfjSxXrJoh4MVuGMqrinS2C/jVRyf7AlZfywrh0NFWi1OPRz6Lsbw7lwmurm310bYrrbG5xdsej18zk+ocARjyhQJZL081c9"
    b"A/1QJrP+O7+Cfa1sFzXRY9Wvb9yLZ6+juzkquA4Vyo5ECLEDYDtHDHAQLUCH0cgu20mizfZXHKp/sL+iRJJhKpD6LKPITis5"
    b"R6qnStAeFKEa9qkFajbbzEHwI7szSgUam0Q/6UKgY1cJsEi7O2IaNU6jjhuxHplkw0NWCFlFDr0E4Wiy3ezYATBoesND94ER"
    b"Isj7EuMGGTQOA4O1MLr5SpXMDc92iZgaVrm6BmDZBdgOYK0O3TztvaeXLcxK4TS7XHZw6LH4Zbd2usPlf9qgVlHxMC7YQQVS"
    b"nLWLPPJmOc1MrF7e65z/vI4IDFUJPFVUIMusolIFBcBmm65G8/0P9osOkR0Gz1NjUIH1iJRPcDWfnJ/yeAqOXF+hW+bmN5IS"
    b"/MneTamIezighhW0LucuFyQ6H7cEXOYnQ+2425Kf/2uLx93//cxsXR8cEGRdalzxxcsyB6I0gFQz6RiHg+B9ZX2ilV3VDErw"
    b"Cl+NPhjyDsOAGhBcjCWHcJhLlw6ucD66XPbqp/QnftkUTqqaSThmc2Uc997O5mtgrCKahyqxFEst0a3fLGluQscWDYBJeUxW"
    b"U+BE/SRzeHCe3O1Y818tLPoa477m4tqY6T3eGMR7x2e7zUHCF2zzpytPGxUM5D3CIKjOqlTuXRga60k6mUEd1y4VqPKJX6Rl"
    b"V8c3NqECqbMlDdK7+b6g+avvUnvZJ69RgeOyy0aTwkpJSCcdyDnu4i6T4zXx4jaIk4cNkcyPGGuFXPJeKHBeNeKi6ebO2OXN"
    b"VeGjI67i3YY2jZ253UGVHQGRFLWyR1u1FDaT6T+m96MTIxzUJUJRgcKeKB11eU39Su4uzaIPKoFLubpaf7T9zlaF+VFLfUgh"
    b"ukvDooKo72lHlPRv17ZXcm9jDjr5nx/Xm1vI9JgBauLMgW46j+vPl7ZAfeTPsdPf2rvGcdGtpmYntmzH2ML7++3d/hdzmyKq"
    b"xOkpLC3gthJjs12uopkpDRhRhlR3mLEBo2lYOIWdyLpEb+F8g9SksUFRYJ+2fcIeuzFSHWhCL/0YK6LloQRT4x5BLkGc6avt"
    b"zWbvz8NLoNWAH4+zkZrf5nX0WI9kbsWPPc3pLbPR3QMWCtwjWnEbfSzcuVlvhnf03v5h787ZbFkor9xTgYh3d87N3Nc0vmUB"
    b"KgSoIMGRju/9/luvVpnBa/4m9HkSIIB2tB37+vCEdLRkLwOuATwqVevGJMM3h9Ta8JAK5xsR4XSpfgzB3jCG4MPGmLsPq7Cx"
    b"IIfYwO1n1WOkV/ntlrjF3dna7O9mCXjfB3cxEH24he8+xE8zZP3zQKu5AgcGW5b4rHlHpIavmmg/lg2S5SCsIpv/iiJVHGaf"
    b"LpuO2ddyfDL7n4V0bmgqsNRa5YGQsG9swgNB1KHyZc+jDpUvgRQH3azpsb5Zf3RayONDXyi2L/5jvb6nWP4ganhiZeZpG3fL"
    b"yFb27XpztzHn3QYuXn39jp9YbWtTQ4FjC6gzz3eKaS9UD0jRNa2qpDiwok2vaGbfoahbATt6RdewjRliuoURzjErvJrywxW/"
    b"os7Gp9ARk0B3FBtwNJ8IJauLXCe6q9ha2N2jmeQOnnE6sgAoG9RseSx11je1NZ9mYxWuu6mDRvGyMpviU4XxWgqgcHJVCxnD"
    b"zAnw+v51sl3Do+8bEGrqb9lfoOn+ccwT6nk/ou/YFgp61qfsPFnunFRrhiy8hEMy9GDLbaJzJk7AncReCSQCIYCHtjucqykY"
    b"0XesCgUuXwzfuEXtsQI6A7I16tD6txQeRGA3p2afgkyaPIyrcVxJc7W6pzC+w9AlwRq+vOK+vDyjPhNPc1Ncb28+xHY1GRhW"
    b"S9k9T2nzj1mtynLWhwLnp6jqp47rFW8iUI4J+li7EjuhUuuyBocDFRhtuOqe9BL/nMZyjwUVyPhQ0ufRLJyd2eV2d791jqRV"
    b"gtA7HLPDCbkO9lIxL3xMSsx/pc521IGhW1uPOPdAjEf+Uw3PDxkMTmIXEx0EP/zNAtWkDhl/6LL41jFykc9nMkD6uKX1Z+eN"
    b"L2aSnt8IfgZ2ZmWWcOzoFKpDPI6SgGO08e6Q2dpMr0u3skfOVThliQhUrJIxYdXvxiq1PqSaSagPMVxWZyjQjkGuRr0p8Syd"
    b"vHr3v06dtXe72ffuo2G+OUBFAWXKbghnWUazPM+SZYSDK9zGKkphyHgV/5YbWODAsoqUomMcigOr1Cl7Nl2EgQp0fPKX3ItT"
    b"eC4croJ3Vzh3u9L8zfKwWqAL1cRpQ2fgDDyaZM6YxqsgCpc50CkEmfeb8KRsgzaBSQowPgV07dNoIlg31z0hcXPwiC5BkAoq"
    b"TAp70iJKV8AQCkSfD7Z8Tul6EDqmIq+kD89psQRkeml86bw5SYB7ygNLnJ20vSfq3+yD+RIOKtAY9j5uOZtJC3BJl1Sg4l2R"
    b"1dBnXaUhW0oI5TnUmlCDL+Ow3Ay2cz8F0TnQr5pQmbaXewPatcrYByNZ20DS5rLwHIvFV6+/e/21L8Dh8RTiVTq2qbhqCxvU"
    b"N6sWwYWadoOxPiKQyPOUDSp+qsaIIu8SaiDiFgqaPivjKcEq18HdEdsz0+ys/UgFWmYfs0hJFmJKZxT8yXDp9IHA67h6qeUi"
    b"O1F8uF07gjYINJIxzYJRgTnjxwUaKXfkOn3ofDU5Fcg5/8gPsvh2bR7/j+7bmUP33lJn9Op6mOkA41YA5PlbMkA7ghIQdCSZ"
    b"TunYZFv0zbfaJRr5mBbf98zZFcyNthqyX/hfUbXwKxw5I6scv1rZnhWi+OqAlpl0fHoGrZ4Zm13JLnN9CeFXd1cbq5KHXed+"
    b"Th49oeCp8ImPkSo+zW7w119hiXXA2/D+919RlAr3Z3VgcsSnzt9j20f27hIVHrvKWvG4N5dWa6QbyAJXPaDVBN5nL1TV8u3K"
    b"FERFg4aCJmaC6gImtMVeSjKkQowqxggjcVdBbcgfbW0IPwEf7yCCqPdzN9/AjBveO+SbLHdt1sPqgm2PSzytbaj0WAu6BTpz"
    b"9FLOuES9Uyap8ODIVBAVNix3IRczE1NOMW9Db6ZN06t/GzR/TRCBSMwtoBwPKMhGbcordIN6l0MTFK10sVlZtgcqcxNUqN+0"
    b"qMYRgczH+PD6a6fr75aZTo17sLbBr+6I2yfZ1JGObHV8ItBAqY5pAkuoZWBEnE2cwRQygqlEcIvecC2kYFGB0FFId+FTwaJ0"
    b"iJJ0K4effT8wtQ+F5aMrnvjKuR3duWyDFvzDnKqicly8AXsE6SjqWtav+79/uTUr8UdSuBQ2GaS/RNfhT/NeXXHM41h8Yf7F"
    b"cr2Z/7M7dR/79gmOKgFYx6rHDPBURYU5sMwR8SihQMS9Zei3/z6ggXa8z9tHA/1xW/RFEIGhNX2n8C8EPNJD/dcqFK6cGg6c"
    b"VOFPVLBfhZrT0hLuMktPJwg9XebjRIgu5NqInDlxSOtPNJkoEkLLMmvJhOUofErXeuxO90PDbw98EcSQLSznnNInAREUzUx4"
    b"EXhyyciKXNY2e6w961QOakG9SgKXX+wWF7u1T23L/wRpm4lc7ALaz/VUO/myYhe2z/Gighmk2B86i0HPti8AziV1HQHiCiSo"
    b"oIp9yckdMpQTn+ZGr3AKOj+FalkPY/CWR+Z9S3o7aNC/3DLyuvp3pAIk7PSw297eb65WC7T2DrV2IlBzvrxJ4bQeLbfMX301"
    b"aZw2rB14TjrU27s5vZ1hxiTEtEMfCX5eNlOuC12wQi73UbL9h8iIqgSIavlsAr4tfhYSF0w5ck+Vy/wYG7wPHNQXGQAfviMC"
    b"NZdawn0RM5UyC2UV5o4khWSTMhkSqoIloaKDK0TTOjux0Cf+8i9pj3h6W7uhQ4HuQ14H77WsT7wD2ykUuJBXWx6SDpDK1icj"
    b"ws5wnapEe5iymstw6ojpUZ9RgW+zx1ZUJLQuX8KUblAbju3KtqlA6Bn/7RiVede3VDKqjahyGJqsntWFq7O6eqJSx/rBO1Cy"
    b"Q4FL3Fe1PjwsHpg0gTr5mgcmH1F4B1D1pB1zm15gO7ZEsO6s+U2wlHOqdugfPgRsJpRYnKRLBSL1pQPDhAosw4JamtNxQLsu"
    b"bqtVLjhBBS36QJ7pI7ge3aFAu0qoinXSf8+niAddlO7v1o+3v1i/RYIhJtlaiR6tsoSzJnRWQU2w3ji6ZKNEkTJxGLQGFMv7"
    b"IJ9ovfycfFv84FRgibHEQdH5oRfp7+1f+G92AXtThQhknFkBsTSr545a4OXqYhuSvByjkHdgxoSCgZOa9ftfpxk9Lv/zdoUd"
    b"kem4CoFmAgxHA1UIlDBzngdIoylhgGourPEmUkkgvhECCQGpHVRQtfbmm3DM1RC4+K6Tfb6HNt8vZXFysdp8Xo3d7p1L8G41"
    b"FUKc8j9G4Y9RfZ6JIj+G75dnHee7j9alOZFvhJomjF0DGPJcAtgiqyYc0ZcuCqhIJtqRgcjV4tzxaRYwbkmAHKsSya4DII6x"
    b"k0nXpmAVgpkbjTS4NGAkZIh2vt0cZhp9uPzycnuT2aJNPDnk4oMPVWaYO8MkCzqopihOjyb0grCEkwtm/EJTptj15tb5mOwh"
    b"4b9b6xI8icA8GMSLbUAT70O10DAIx/aMSgJc5jqzGwk31X882m3pLB3iJk6bPxQYPmBnWcwb/vtVATeRzyJ55ZO+bbJkqDLT"
    b"2VAUm1sibM4fO73zeHrmOvtBxd4QiqM14GhN6wZhOjLF1yZ5BE8cLDBPpZmdyVVown0IcrZt0frWFWTwqL7NtwBnOmk0GX2m"
    b"BdnHMqIzACWYQtIHQKi++Ht+bakn9KJi7xObPEJBqohyAEBU/76+2+6dq/DN5s6s6A9ZDFEiBlj8C24Tl4dz91+uDvMX3/04"
    b"Bwn736UW1tlp3fcTul/vrqy783eFDjuDRgC4btpqeYcdMKMy9geM1Mpyp7rBS6vpuY5l6obsWzm9MQpIvxF2U+CbX7oGXrS4"
    b"A0C084fgyZRcT0yOaLBQ4AImJDYTDT817Vkje0xuGvQJ82ESBIK1cvfrx81+s71zPsjNh4gWCn57hxgV4VlCDY2NvLxUORiJ"
    b"U6nK7JpJngGJ0IlVOVCFoBoMqHj9hvw1G0cN1pJF8fRXoUD0zzCncb9JatzFoHKfFGmFm9ezpYh/giNPS/+EReSHL3k06Xpm"
    b"iTBF3UA1DYt2vSTnh0eDuUmkHqQbJ+psmB1aw9AYQnvWZVM4EUVZOtKq4UGlBDAbAYBW06mWIPqekOtkJUH06akAO0HMzWpo"
    b"QAmOByEx8EcE2FyYRckUGvKALpkoFDS2/aVC3Sldk0tJRF+eTi++2aB3HzZ9KrzR6u62lk+fOPam/JgX5N2WYAtSgZKROnkY"
    b"1enLU34xvN9O5vgtRvswk5HJDw9r7Z5TUlJw8Ck0O/cVj+iynqhAxxOaab/HDi9wt/pcH7TLjuruF+yT1+nd4QMLFN2Vqbf1"
    b"M+CHrF8hhjEtJAF1yTJN+4RvyH8/4T09RKArXhmnvUV+Wt/1Jq4uR5YZsKIk1FECFk1lhLU8IrmfLhzdm2KIzSYO22F0HXRQ"
    b"2CTaN2M4bovkZkPPtrdhcn6s74YMx/fVi7DhEbfzNB423T8N4oAHaFTELlcX679vH9bgVsrjmQevkvxlyLKcnPTG/Wn2U2nf"
    b"j4oQqsUG07yV5h0961CXzuFK/8RK1HPLhS97QBw7R+RCQeiGka7gXZQ5e4TvyZ0BEvCI9j0ZygU2YsQDnYWRJcBUwCubvBgP"
    b"LzegICpC7Sz1R2ZyhwXFYPAG0GyhNr+UZ2t7R77bba83ZlO4kBOZicIwCRFo6FsUzQTbbxVM3/FwWO3bO0JKfoQzfyGmmALp"
    b"uDChOun8fhYghUAqB+Q+ynrz2d6C7g3LjV3R1Wosi4no/v9Tj8lvMfcjFcgm63PM+D3NbwkjTz+nd0/nvPxE4LovPn2pe2WS"
    b"CIzyo+pcyGmMBG2Dps0Zhy0ZvaJwIuJUnabivBlAD0iqAZRZzpdV4V6DkL/M/O/q5v8S8gtR8jMXsMm8Xz4XbOvzRRwV+p3z"
    b"E1l+uJDQuPiiWFmfA43mIMmxDYY/3lufVvSLOvKLnL8AIxLJrBLvNV+YVUJRpXuIFfjQG/10+4hbee9yIYhlc1bxBqZ53R/v"
    b"Npe+d6i50Xsttzj5tN39ZH1al9tH68U6zWFq+rVdrVed0RTHaX4Y+oP0tQxTgBhKYWBKGuYoYr2e4Uw1i7rr2Uw/SfNVJ3pA"
    b"sxLFmLh0CmokQaPPgNcru8wlJV6ELS2nuJM9Y5PJ3fv/o9TZF0XgyyarrKPfoXOm8CIXGLfoCTQsehmV5zA14ZUsi8tHY04V"
    b"N5uPu/Ucc3OIgE+VJ8ttNO8DJjzwt4MXNkxNu8ZXiUI2eGU3KW8VH364+RsNPShMoVLA75IfenKzhRnJP253m78Z1cIs4ieR"
    b"m4tEQF0u0F8z++OcR2vx4mn7hHsO7TV9SMFMVMSaIS+0bTPXZDXioPX5UCP13b+TUr5wOAHfPNHiDc9zmOx24pgjAlan5Ofv"
    b"rQkFZRpy2ed/QhJYBBkKZE+4mPkN7w+zLRSYS1Tg3C9LvP+jVR8336K/n56pPiwAE0q3Rp3q/h5W91OviJc5NKoqSs9XKefR"
    b"mNsI4q6TYhdQJr4weo35GRXxqNtQAGEAeuK5xkmTwSVFc8dFAdqUYUQjZJAiUmFRCW1fonNW25Nm4RnUSNsSWf5maK4ChAo0"
    b"JVGNHCHfZ9qScDC15+nNtSVJJX+ZjW4fjw/r29nHmDbwEABmrfnqNwKDBaxT9kPK9RKmdg5e8JO+5ZLlNRHmlG/6v3a1PeV/"
    b"QoOL20Rl5MyrEJbbwKtGh1Nk/M6RfWC+2XNtSZ+7QTpwCJnNKBqmc0hNLmIqDUtYlWc6m3fzMLgcR6MEvf3cDFtAs+Z3d9bx"
    b"6xlav2SHBE25Vjxe5/jHiUB1WV+FOHu32q0Njs1Zivof0Z8ezSURSQjnYhttTDve2O3m8r0fXMXMFETfTZ7knUFrFMZDN9D8"
    b"MrvbDqRhZKUovROvaRy60Xozu0Ir+Ljl+n1x8s3Fvgi6JTgvl1G7Lm8eN8Wgm3xxvzbLur5cD3dJ3wjcbt67q01PInKx2q/5"
    b"S8bTQYUC907Vej79bWVW5vbi8WGzsy2hN/v7zYNvCs1tKeVo1yqw39oFodrz5ZFn2nanOaMC62SUSzJNo6yhMBjyg5z6eV36"
    b"xkb8rCtcYN2Xc/PukITLNh3GpUgaLljfPEfz1vj5WJMzFX9uXYPHf+Zw/DNEgJ1SX+mcFj/5P3orQaQ9szNYTU8gdmR6lK1I"
    b"WJghhQ16QkHnv+FTUqResXC92VJBZpH+107aNw+ggplcyyN8H8bmeG+NCw0lJ6HAW8cyF8TbQ+l+TOoATV0F6Wnj8raIqq4o"
    b"NX+0mz/yRcZXcfM0oaF8OhToVKyImHDfBmVZIS2B+Y/+75UYBCOdbWyOJrZMEaJ+gpp3zq9m6xlLoWNIVT5LcoAG6nIq0MBj"
    b"CLGG9CnBcMPJm+3uLiRcMabQSaX2lQ81bX865X9TT0YLSfOZpGtVIl3sCefjP6XEM8SoJT9BkdNjH3h1aHbSXPoQhVQI6TLo"
    b"q+Y32V99Sg02VhEZnX6IJ5jphJ05gybWllVIsQyvFCxC97Tis2Yh8ScVJ+5/H6wS6NsCueU+zQFrurXm1Iinf1eDUAOkdcR0"
    b"M3M9P8Q+JKPbLaOh8aBUv802qvGo+v7h+hmTHOhUKkAz+0iJnAN5SkxJlXpo7E+Igy9SxvKdz+mYmm78xlMbZzLwZzsq94VP"
    b"HKTPVNWoDJbPGD3QENmhgpm4izpiGV0PRCpQv+WcbNKxRrrSNuU5PbhsWEOtOVXZbKKees5p1chtRNo4idhxO9ciiiejFDV6"
    b"OOscueYxOYi001IbIzTPahXX4KGlAhXXomVfsJh4IPr5VFCVebclKS0dQtNlDgI2gCPp0XpBWgvVy2vMi6/R28o/sK/jNBzu"
    b"9/oQLhHIvJfr4CXxWfVUYAtdng/Bk5jSXlllJk3pgPVpccu0qS2TylKdOtB+9er70fTicWCRXC5/zczBKufGNLjc+CM27psg"
    b"eZ6H6nC1OvvJm+dW12gjK3kmsJ9W3hu8rItw6PuyO4S5yXyfAFGDPVSXC+5Kf1G+cL0cIrYBHFHQLkndWdMtS6KapeZhUCvn"
    b"lK6xgXe5KN9nX/yyW5v/vUp2J7hn1rKCV8EbVU3OLTskGvjGHKmmoy57zXzKsOXn5WqLyBVOVucn+4zQmhwab+ToXL235+Tb"
    b"7idOPsmPX8OhFENTw0Oq6PyFsx4mNtuLOvErqhJ+hV5U9RYkkXfC9T15+fpPf/nqT+enIVhBsrVq1KdrYOKX+rjseGZ21lep"
    b"zqhAq6Nz8AlKgzV9tCmRnHESnh+BYgclAn+lZqyeN1N3YZd5H7gZbBs5Dspv/Qb1EVXy+QG25ajdfrvt3ns7z7FA1nv2h3x/"
    b"F8IOiZ5X9mX+QAtM7H01apL73xfudxRfOyZ6lxj5N3uw6W/37vEGlZFytszJhjpcB+ZbS9++g5eFtA3RBKF3+pSLUsbFmFEa"
    b"qMjnmE3akCwh8i18lk2dLRv481jW7ijM+0x1fzEAUovdq4hAoiUjlnPE8qSaFENRUDc9utPEclLNlL+7BR5UKpDoXRfcGbJp"
    b"385ncPtotqxnCPpk2SHTM1PxzJA3NsI6X6QC9Zf9N+/s48h+Th+BIwLleolS/IP6WRiNxWxfWx3Uu1E+PPrN9bJMFA9hWwgq"
    b"8L3LRPhjSAa857c1bw7tDxF3PE5R/FBoDdC2vQJAMzyg9zwPKMymAgxbqSr56c01KPZEV2kiewCiC9s4Bo8WZvev+srwY5wf"
    b"q4WlTkfpBrKoe2t3/HX70/rsLEwBpG2To89JV8A9lMzah4j3259WDqv4cfVw+aPdSXU5hiVdfNBVfPAfvsHNlTDURTJjIfgC"
    b"2z5nYb26ulgn0hZatEWJQJe/IV6H57aLc+rEgQ6h8/wm8n2dSX8J25evnZ/iyt7Otm7gYbUrhklu1ld2inb+FwPbFBSceT11"
    b"wV6zVmwFv8127oS99r/uNjfbv/ZpDTfmzv7n3dXmcj00TNibB2R3+eMqtwq2ekkCEhDfMuu+uljvhgqmPmqZhbERI9K7w1iX"
    b"ml/rZG/zxPMnBDy1vpdcrXPX7uGdASmiQsSIZYp+nFXq44xJJ3vI1iUjS41QiWM/R7uQ+TAyMRna4ghWb7IJ0bAf363Lu1WM"
    b"gvOI6CPIPB6yiXWZ+XhFiwiUyq1Y4FQbcje2cVOtF9wXUniLOGo1mbkoM3RtzO3YK/5UAH5OcRzBQYs0Ci34IaT+7a7gPpxL"
    b"BLKJrrnDwwBZSNkAZCVzO3EhJPfptItGYZuajN70zrp05JATG9QcuZrf26lebW0trc2lZUPjwGu8G+uYkEAwrp9kq8aTqq7F"
    b"KS3pabGMiwgEdGI2eDNdDm+ZyTR4Uw0cqJI7aWKqOrFVrbu7ZOGOKHlM7/4nAtVA6YlYxNXEYvRxxBYLr1rAMLessTdXN+bV"
    b"XfVZHf/HvCjb4n/+z7Ozl+YbGaN7u6dDCzDNpIiLw3DJ3kT1ki/5BbLpce0ZFWhNGbqS61NzSSIA1UG5DRXMfv+FseqIZJo2"
    b"mclb7iLRYxv7VIkOc8U6uAVVo3kjzpFg2jpZr1l+ud77RN2r7VTJGnyw1e39zebh8Wo98QTYP7NGIM+H1GEBPRFENRjP8RJE"
    b"CEQgn0HR6TBO04FO0unUIxpScm2uzIQ2131VhI1nDKpJ7zr53kx5d7l6ANbQDlXUDhgCcpPrXYWbNCOSmDiRshMGVF+MVfOf"
    b"cdRIi1VxnnKmZtAq5yTukC+pXWBILE2GIEdGSDhDls+NUcF5A2l168tN9uCFpVAKocrI7H+uidW4S+s4IYd55ILr5xN//Qif"
    b"CNvhG7f4GjVLdhdwiTMw5hGjt1xPU1Q++eXEDgFUsBjjTaAl/wNZpl463Ucq1VFdR5YQjKECbDVxmK5Dx1I4uAIGT4E9Fvx0"
    b"Hh4vthOrA/vbKxxe5/UC1zzwynt3zL8NTuJPQvCTkL4rKPQ2iPz8cbLyqtitzE20Xl1semP8ysY6wx4L6oVlsX3/FUWscNmq"
    b"OVc4FyC7gCqxcFCXaRgKmjgZd4ETNtVjgI4qSoBROrLHQsq+sKnrT+uRso+fSYMzcYT/SjwjRGvzaanAzqJ7vusTfn8DaLZ1"
    b"Bv9l/HzMHMqyYttMxD+/RMeoPlBR4SbQ4Q52yTrPNLp3jVGBip0VoQ4UxHX/XxrXffW9EOeRShAOrmB3pZLWxdPTgSiC7QZd"
    b"AiN8+q1eVB6Rg6JfSlQxK5mYYbDixvbplkSgK3tolj1s852wwrEb1wOyBLtaNQeBJV5qGJJMyBPgyUo+I4h0nj4qcAH0pxuI"
    b"dFC4M33Rq8bHc9hkcpgA1FebrfbuVU9+9Orrd3DjkG5ENhIi0BB+Brs3HNR5Bqig0jNR5HdRiPRTm2qkCcM2gKNta4CDcZxp"
    b"e3dpTmvQWInH9VefwIQAnVMNDl9F7zIVQJKoFqQ2jLVQUU5DQXIa6OAyQovVnZlDRUt0VlsXit7NJ3rxSwAbSfcP5LJEi3Xh"
    b"PBu5zqV08AqXQPPJB+yFv6BolGveJUlbKOvrxGZXUj5B2XGOkwyeBjzbs7HNBR8mffe7MfXj2yj14/3McXL584BcZhMRRiv1"
    b"2jyELpAzJFWIcqpCk/xkHWEmFbikfh5yegp3q7u9ZSe05r27iH0KmDkU33zvtD+q/PE/QWr4CYlwHCljHY0+Z/H5yovzHIJC"
    b"BJ0PSssldFXT/cgDa7p1neYsm99q6zoKe4oX0VyLmF3s6RNt8cbwGrZO544sd0xIAQ5UKkhkMyTtqvfGrrKr2ptVHEKFCKmI"
    b"IH3NvoR+5+/sebjJQdgmnbT5UROdN4rhdNz7gaX4LhFdkQIDjAK4MXKG9H5InR9y5l/0SfS2XHADbPvhyLULLBKBURbrnA51"
    b"2Fwa2FaW9c+2Enk2BN83hAoihuqjNq4EjrNQ4LzmqNs+DcPpy1Sg5vIV/+ycT1eUEvcHoXgUl4FJBTKBMt1nX2/MyH8L2vby"
    b"Y/tnV4JHKJdkeI15fr50h31zJDiXpMwSYokFPf0s3utFeBLxzNUrMz6U+Q54vSL3v//05VfnQNsbIHn2IiqQOu/VT0eenL/C"
    b"6HfQdRzRBKKpOJ8vyKro9UYb/gn6apkltUGZm9+fFO/6lp6n7OraChcK6jwW7YKdY3b7tF8EdkRjiesk9nmgAptmVi24b931"
    b"+mJ0WXIILjETBFCVHaU9T43qIDJvKwc4IKctUIHGJgFPvKh8NCEUuNwi9PAzqT2uYMZlbZPhFQYQiMB8DVkdNIWxaNkqljyW"
    b"CzhSQXVEyv3NzVzKPcXQFFT2RMkc6JLewpJw6gsK4LrwNoLfz0xGf9IVr/AOVthHtpqP4JpbaeOD8tfOqrz8cf1h+3gyFE7Y"
    b"sIavNjf/NrAFyFP+Q7rmuFRgEzDKnFI2uTGubx4/+wsj6pTRn71eBwkL9CgafNLW5nU2OfRZLmVngu/cv/kf0PH43j2uIG+g"
    b"4l3KM/W4kvKL6zMqQNpEkSnHnV519pVV0ByVCmT8qi9tAscsl+eOoIJqqR8532qODqopShuxZLCbImfJmV/zgF0kZUQDTAQy"
    b"fgMWpF6+rHIglT6Lrm0MlY78655p9d5cxlBLIZFAViLpaZ3JUf24GVJfiYFTQfWZrKByPXMyhhvqratCG6vSYCUqyFOTFbBY"
    b"C7nI3Ri3Y5ws9TANSRLqNdt6lDIwdzlXcTpG/cFnzpFpaXwaNTFH3CMSoEiqdE4Z0Lv17RYL4ulYJR3cMxo1JR09pMh0i7J3"
    b"gYH7zYdRpzVH3AX4bYQsTIWXGnmICQtZZbvsEvUyPZewTMfxyO0fjZ218UTdAUur7Q+yedieYJagK3r40TJynvKr0bOIgHuU"
    b"Pl4SD+ygHm6LV6sL75u0eefmEBiVWPBgDS59Gx8ySe7zOLlusqSy1hoBEYiqsEucPKBAi6okyDhHv7WWZ3WT/tRsAlRYhMBk"
    b"u1MQ2/OOCEQXf8HI3W6uA5rREQeONfSWDATCZcTKll9EsBzCUj6jam1ut4/Oy8t/uN5Dp5ELWM8fnSjr0d0Kdz/y10L/+uso"
    b"mEzBwvyeL8PcobXLHXrLDg4z0Xb1dGb1+m1uVqgqi7vN/f32Bm5lShlGh6/jNFyZemhu6UPzu3XUfWIOBlOU5Gidv8n1DPzO"
    b"NyYq3v7x9feQz6UjjlWgjWphXmQDvP58ud7vt+nTFJzrNbOUrc+Hwu7bMEe2A0a694lEni0q0HmAQ/neJCHEote7LOPGJ/Kg"
    b"jDgN/fmoIGpMLpNd15cwo4YDSzg/tv9EBT2g5cFJ8+GACp4mI7Bup+b4hSI8YfaKrsHUVzVoHEsL3b+MC91ljQoOspJRG1+m"
    b"C91Hs+kH89fZ6TgWYBDYQEdm/Ngum8FwxbVUIMApJ+PCbX/hnF/Ya23QNb+eKq2+Dq4ZJNiSSM/UaOZ2Nt/+R78PfM2wr9O+"
    b"uwpqinPzkiXMq8IMQslygX/pU33XwBeSQFGIos2ermffm4/2Rvy743jf3fuaO6t0+a6rjjrno7nLx8x724f1gxnFkgo92MvW"
    b"hk4ubta39jvv7IO/ebSehGJj7+Tr7cYqA47Iygxq9FsHyi9WixstUfEsD3Et1Khc1FAAUDNjS/fc32w+rEb644vVjWWC4BEE"
    b"nEOb/Y8EdxLCqdM5eT01Z/uhYr+0L3wFQYvn5KCm5jOjV7EGdtwH8O7OGhoCWi5zXr3jAtyTesetU4UzSaQGzs2E6EU1NEaj"
    b"AolRQMk5PcLo2acoelZjrJEI8kre8hlI72erST5bfVaL3PvKZWIVJ/e+tYflUEDLs4E8cBkxD2nWDD+46Us4uMt4CgV17PiW"
    b"ywlu+k6Y7wkDDB1eIF6FpCdyafvWMWjXw0K4rkFzvoH0mJyFPd04CS6VcKQWv1fbs4VxJ+gAPvUsTmdffqWyHokl1dt0TKUB"
    b"RHVnVe5qvs5RaUREGnTsaEYaY3zyqFrxYFDfxVU2wPmOBuzX3xX9d0m6ANex/8g6fPnP5Z3kVDDjQOKujgtzdbjT1d8dBX95"
    b"+P6eVBCFpek+Byohn2A2OCJYN1IDnH1U4BP1ZfKpTTCvYJ4+g+R71lOBKhcgLR1fwCfzvQM1jH9E4ncDVc1UUOnotQrnwG/6"
    b"0DvQQINDSdjRzPiVfs5p+FBDg9k45SLD83b7sbdBzPVtf/8NITGNzNEWSp6pIKqakgelEfNYPi2HspdhIPqodaT8ZxowzBXY"
    b"8a+vCiq4+2RnkjG64rG86UgE1icBD8jMfL7083nLYPhHipIlxWYcf6WfBCb9bm3+7W/OgDRm/dreQ/DAUyogMrm+hlo/w1vS"
    b"ArutRNIbnB5Jqg34lGwM0dy11gp007vebT74xuVnZ64z+W5tvuPd/hdLX3G/vnGtZIY+POZuDv8/8HdZn0+Lj16de2x8AMqW"
    b"YYYt3n1Mm/m8QuIqy7jpouRKficWpqCp9yfNoymXot5CI5OcT0CcRYSEQae+7ZgzwCH6lCdKwRJHKiji6BpAnm4exPaVIAJL"
    b"mJVdRNAHzO253RW26MFyJtyvL/957dzH4ZnplQmnlhtV3NF/9ZUSvpJgKCS4EMVp7tfqCpbExqZy+nq4odbO77z5OPIpczi1"
    b"bQZHBY5ParGD2dojQ4tlY5JAd3aJVDMggMwvuTAfi5uNzzNosVnFs2I4UnYqqGbeYNJ+9GSo4yFLVaQvWN/xmgocX7rMOVTG"
    b"Lg75VhV0WPrCS5EKphzicMaxQoGMMyTkfP4HScj4hofD58IqlEiCLI/J/GtBR6WCRGCGW68f1/F6IW0NFehDfSvc2F7b7lCV"
    b"4z0P/UH/H8XHBal3HdCqUsGc0zdPRErT+BnUDqfX9aczY64H+aXvhhy3H6K8zGhMSocTgxyholJulu6MClz5wKLlOw+SW3JE"
    b"teSq7lDh6GYUDmwpfRW2br/cft7c8tNTrqS4A3erlBmVbi7AjRwpVCD0IWHTgUje5nye8utUWzIEKrDUCE+LnkboPye3unD1"
    b"dKGgsYK6fPI110GHT4lUMJp5UC2Nrk7Q6KbDUIT5pST7zfocaiiNWRjKH2X3owLmMu6czfbu6/cQ3u/QrdGR+LE4a0X+rYUX"
    b"tvcZTf9tg1N9QztHC3u9ufXOF2MMn/Ir4q3gDljTKj3ndFn08KsS3gMqSLwHhxxEVUbc2uQRiPN0uGlAR9QwSYKOaexzVWI3"
    b"8yYTucly4fKTMQ8YxbFe09m0mf3AtlPoriUvFx3MaOJUYF8UlY+dHbhUja1pUyWkvMmMpVVORlDa/OG3VmPj8AqpS0Qpn3VK"
    b"Rh+vY5S64r5+osLb7oH95cYGb4r948XGBwZCmg/B74rOXvmBwKaFiSjGkcKPUt5GEqMRtnBp1Qy0T3oDaA31SUud3exn9Dx7"
    b"VJBSqSZt9I+bq90vjzfm4vv94N03t7DjGLFr/evNmr8xrK+HHIOegKZl0f5gXtGrNa12shCOZvtme+kE/QHcp3NV+blLX7YH"
    b"UYxFEedXKU1clZCFRwXK1YPOnI5Bxwp4BleX65u1009ycArhUiHnabPEGf426S9UhWA0BcNrlfVRqUSbrSiIxcFpXDwd91ZZ"
    b"qvxkMDRgVJxz8xk+UOPbjUB9sBY5ZfLbdd+VwTsuR03xC3ONPLqtv7OxTn8wLGva+sPG3KYvX9g+61PntqBt8ouC+32tDxlj"
    b"18ySN3m/jF0EzLH3fg4qqFSUvHekoyMcV8LGGbrKl/p5ImeqhJQIFTMCLpsUjCugG04oUH1YnctVmIoBk5eSIPx4ggztK/C7"
    b"uaGXk7EpAS8JFaQc20GZS8g52rcIGVNqeRyjyXcER7rcp+7IqHDqjxK+XebXeN8RFViaq+YJKjeSAFCBV7nVM5yk0oxbh5s5"
    b"FDi1u6IGqFroBnnLgLh8xFDQupgL+XJqKq4aZ/NKlsXl426/LW42H3fe9+4KrzxPLnrfAgSfihcKpHMi012pksfLb0iLZa7S"
    b"PVamAYg8owKbUyIoBm3VypVzD94cDkvaoanAthSv2PlMGZ6u3Y55kvf3mwf/IPMg9EOlNCVFN7VZqwcXX3z4x+524/1unlN+"
    b"fes5q9l9IRR+JE/jB98oSC+pA7X7O+8GM+/g9nJKKXkbWhuvwxYsgcUWQrqMCyrwTDxk/y9NUwsDR5RySp7y6+Ds6VDgCpyl"
    b"WnIGo/eGA2lwok2cPUE20DfuSu5fgqmn0++iphmIo0vAMRZ3TWGiYPLeF28Qv04wiHQFwFRQYdGBOrLbNx2W/nrp8uxp3uVz"
    b"4Ai4d/sEGphPqIe9ScWCL//zdpWDkQjjot20yEHNlp74yOBpDsYMSQW2Qp9HUWe2j+o+yQfxqQqJ/nhIqQFSQTWyghDB/tHs"
    b"6M3D46YvNPRdVYOQ1EuZw6NXo63uwIjhc2wMhfNSvb2SmdibJdXOpQxffXuaiEBmF28pSSKMiSARu+niW40DcceTCqRTChU3"
    b"FaAhhDKYNBVhCKAsPx0VeH46xdyjM4xD4VDu/aMCz/2UHFvFBCFAcyh4KMffGArqvg2QWrDP4MSORcRRwI0CCAWIFbotVYoU"
    b"JzhElkYw5MfJocFSJpzWihTOvk7mhPns0cw3c5n6VOB7gLLT6jUzM53Bpfzlv/dVmWHSKLP/GvxwrT1WDSjT0BQxqCda/31V"
    b"XD/inIhvlvSrC6E6vDdcCa8C/ZAjXv+SKku9kvSO8HLy6+wyngOBjdfGH/SYLLVoQhRFdJGpQo/F+yBn56Wjfzn5QYhTdiq9"
    b"cUIFUGCjFjSzX13vto+fXWys7x7b5DBVSzB9KZFcBhpZzzPxhCIze6/6EEFUw6SOCHmGQyrYqD6DvC1zs2WS0cxkH3qyBrhe"
    b"L2RxSpteU0TYSS51Kv8TsGLueX6JtgeFClwidfoq5ENrrrlQ1McwHNjcheKMCuz90OUUi/yc+Vk1cMH39syMRbAKCDBAI1sK"
    b"5G0R22BHsuuXLRnnV4/e7L5OXOu0habCOpveJWwv1t+T9MkX6VfE59RRQdQyDr8U1Z8XlFvD+GRyVqE22qBesjeu1h+th+T/"
    b"Tm8Si8rf6NbSosDCseEdpoZS9uwT/w9rwlxtHj2HyzriAwTMEn5E1UW6cGw9fNj0rqg1cPYU3BvtG7zThRaxQ2OEOu9VEZrw"
    b"0Oc68BOSOCHZ1xw/MwrMxbeWKRebr3FiKwelcEKu5Z1sf4MvpPBCUX3vuUNcroQR0P6K1cOvu80qN8EKzTERe1COL/8oFVpl"
    b"ROBIbY+0yoJSSaoWBwh+QxKBa37EQy62aRUx/iiKy3pv9POiaETRvXOIMzGnx60PrcyNX9Hx6z6k9ayz8J5VFVouUaNZdUQT"
    b"e3YLuFy6CFBkNK7J6Ntbb/Xjnes8s3P/dbk16s/f/x+rbK39vuen6ipiqUABp6BKRGuSwcjCPFckmj0DpOM1pQfLZTO86+mn"
    b"c3PQdGjfQa7MDZ2ySq6nRNxPkofzCogKtSrzsZpMgGbc5O6Z7314xpLtAxz9bgyC4LdpLUiF1h5sUceuJTiXRB1ESgldx9BE"
    b"wpaY3hQr1xmFmbgo4W703Jb1UXvFpu2yQBL2SqqpeBB1G+/4c3cIxrzjl6vdLuGyVMTYIp/SCurfYkb+4SSCKBudfq5xz2xu"
    b"3Tfaerf58FeK9cPG2FO2tczQQfVmfXfFn/TeqlPEuIrvmBlt0usMKTLfcGS8zkSdCKSwSN774SNxJ3GLw3DcBp4b0aSCBOBR"
    b"CoPZP8ZpITCchvFVyVhqiletAqOmSJ9nbwKGgtY6a9PRG5XMCnFY7kIbAlLLYFuELaFW5QkLaA3OityVwtLxilIdF6TMhiUJ"
    b"rMIrWjUY1XmGDehV7fAaLl1/v1nriDXlyZGqUC8lAgPUPnOwgIxvz3AVaqU2IT6rCL+ZJ821pZhQ/ElBFKJWSEyC28Uas7bQ"
    b"NlGASUeCCan+/suEDczWu1xNATcDIHmAyqY1hAKfJKjmdd+sWsDtCDc6CGw9ozow2nYheQynXVOBZ4BnFeEEsYTyxBI9zxkW"
    b"Aznm0twvqPAX6A5Sp5ivtrKK8Ppz7/EhPZ0+tTxig3N2FfQ6Bzju+6lhVVDU9YPMgQkK5pmps6rr+6GC55xW8Lyd+A+ZM93a"
    b"qicqsM+lyM0tbt5+ocDjWKFuTAQRa3j0ntAOVNnBNRm8i5nplsZwWBRRwhREGfegSCmFqQaktnPYOfv1fbphKPDNbJbMp895"
    b"HLIp3vhD5ZyN9r/6c/66P+f8bAXcIrbOT0Cdn+IoPabtTls3xXR8FEFFkAljd66FbMjeBcPTRZU2Dlb9Ft9P4vcbnHxPMwS5"
    b"hVMIV7nj2/1GcBUcN1sxUEe3RaIgbbsf/Oyg3JDwQQWWCBWI7I542sS03RBUYBNgFQtntlqxuvvlZrO3N8neGMs3ZkPui/3m"
    b"xr10Lq+eQ2twGTM2hLUhh6ItC+T1KO/Iue979/gqnY39Y/FFIc3Fr3LgVj+tiH6vngO84BWhPhOtCpV+hcWDaknzdqctCh5I"
    b"uoSWCnPEymMCJLE7mkeF6bnEJ6XnXPvKu/ZPnAZ+5arJ0YTRkNcEAhtp50DsK+ocBY87M8e/e6fA74sxrMACudIHKqjidBqS"
    b"OWvOsVH4it0v9/a9cY0S7rcumHS1vvYVTTyaKmO0nBYeMg/6VSte+Ga0u4+7kHAQRq0IjKd8qHMw545Uf2zu4dRSbho+O5EI"
    b"PEHyMnuMIzAIR3TqPBUoHa3UTNRjqgVa36w/DuDee8PNrcZPVCff5/D4vrD/N4SugsRLcAfnQRJJTqFl8eCbKgy5VHrqYiPc"
    b"1hsjrJTcKDdP2CO1802onO6dIaW0047YKMPhG9wzTdQRE66NFyyZozL4F5ixRoYWNcFqLZaWOU1/6sVn2SInv2LALjTclpbE"
    b"2BYA3Kzd1MFGOOV/lzM4qEDOrfm4AubXje55W+huc4d8JPvuats3Ku+5jrI/AS7Wtg+3zeiHi9JhybC27EGH1koZJw2GedIu"
    b"GfHjxhzYjWtG5QpzH1yfnq9evaejuz4XVBD1ucAPvEq0XVxlt5HPKdMkBHCwqh6wnDJH0SfEUYENTj53lQ0BoLerKOPiyikn"
    b"b/AD7Qfn6t71auCOus0Lo+sm+hyVJ5g4GvVlIvCvD3t5jgqzvTprkobKfBPpjVNN0lEa1jX8JOVKQzEBFcTJ8Ud7bjVJgidb"
    b"zmpxnTV85fwBsllLxM31Cfv8mFHBdUsEqoZ6u/jif0EUn7evzomqQ0drYXjf6PyJqkhNPJslgdCOti2r7ZynLxs0y2p09dUY"
    b"dc+HcW9Wu1t3asavP6aUiiqHpRFL5NUPeoL4kf0rX4OLb+nFbF6y9ed1bnSFo8/pZuZuGetVfpD80EZDqMnQnfUEdXrx0LYy"
    b"NVShV8MLTd9lDr/Dqfm25wsC2jRCGoa3c2g23lZDZrPKpHiMnWb7ZI4XPSFY3180uKlrdCZSwUy+dOiQSoVOmGvGFzOHAuFM"
    b"/fbApBXSX+UqmGL6buh9mAQ25QNbxnjGfC3hU6Rq4orynf1yfuWxwHN8E/pKTx7I8XdTQdVEueaxJmJUg9WH9a0jOd2tPq/4"
    b"z1TBNrcISBx/tEpFh0UcHePMnSd/mHiUFj9Mm/BSzDzXKRqtD48bq13D811DgjEVVOWhrp8EAUcwZF/pWIMuosqZgtDUfC62"
    b"u79ak3Hk4WBn5qsBQbA8dp1MdiQTbMgEjYlCBLZ0NxsSTRBjkmoO2CsNrB4VVHXWJ6N6DWjw9hQvCkiLzc3NRmMb4ix0zLIH"
    b"q0UxZngVEgRRAqSxybolDptvbVb21dq6zh+2j8Nraa4Am863uXUHfvv4EFUv59FlfnklUdKG6B5ewy2hXDCabAupq0IRpbma"
    b"oY4o+j8upTcKXvJ4rq8BFUgkh6vYAFmka7bofmqhNq0mz/9xI7sALhUobNhRMS/IlT9PqReEDGj9Vi3UtilBEcKH/rtBdel3"
    b"8YsxH5XoLRRDwyw0RCYrODy2W6JteOWSNZM5lPQnlzCHyEB+IoAluCACJWcAlnGTAYoGlMiLsPRThJcKjkgFWkcQT5yIDS0S"
    b"FBv8a8BZVSXdsa5R/PaRH9pxn1KB3as1vTMOasoVjtZZU5QKrCOkpMMH+pTbRnc9S9pVz0nEjm9fLbKResImlb7yFtBOhWO5"
    b"vFYqiNpfHj24gpuo93B0dPD0e7RLvkczj1GLhSJUAGTr1UF1IgDVIQ8QEVgeoHLZGv4YsxmFYwlX+U0EtqK25l+grBYRaQ9d"
    b"mI5mQ7VEYK+rqpS55y7o68l0QgyH1FaVDAW+fEItRNjNI7gO31SgsKY8Po6UOzwztoaxIyZI0D5oalFa4cghNDbCrLqcWvDO"
    b"93d7Y7XD3Mr4jP0OfANKp1fGHJ93ARPnS5kbWJc4MPqyqsM6BwY8xt+u7Tk0GsIp+wt6LwcVNGcNo/KMSZX79ecHW0aHt29H"
    b"UoPIofC9WKgVS7bTNHiYm0HUHDI8LJ2M4xsV6wS+H3wXNp2QWxsJB8ITU1Vl5ussZAcmPdBDBO1Mny58ccsyPoOJ/AtrzEH+"
    b"RWZqtXOhE4H1lFQHvuzM8J4+hgp0FQ0PPp8sOfduY6C3p7ZxoOpqM3pog4sSWGaoAFlmqtmme5grDOMhQNTFo1ruGLzd3thS"
    b"kCi1OkRoHac5EbijmjqlVXkQDQWMqgFGRZYDuaMnp1ZAo0sN+2C8nkufCFSsM00pTQuS0rfJlKYYgwi0tH5BmbziEphBBlWq"
    b"QoPA+ZJeuj1KzKCqlmRQRUEQITAyIaBGD02LY3hJ6KCKoNhL15Y+1bxtMdHKfhckiXv68iEIRm4/wNNkVm1cvMnoOFPCbErN"
    b"oXMocVKYJB5dEIPT22o6F+uJTNHYs7tV8ev9Q89B+AmpiISA0jgqSFics71sFsQWKIim0/X9Acocqo+X2F4S18a+LU4KNneG"
    b"psxQGPotjVma+JbkNhnv4R2Sm9vQnZnG2Tq9cbxnngqq7HHwizq+ZmZlX719lTsLfcmdgHulKw+F4L6T5+ynTInxNXV4Zxgh"
    b"oNpVIMGh0Lmn6w3zdOU2nSxhMtLTy+eA1skilx9skuyn6iAkqc+WAdmrvU94vl/vrjaul57FE2UO0MZikFSxzV3vCTMsMyMB"
    b"eznVT4v9SEFx2vrDysXmMp/J+9UpnSFSZ1d8APBitV9npyLx4yT4OqgaqGZ6tLw0kDT+IpBcggpkCywkOB9jND34+F/Y0RQn"
    b"FTHvEYEn31fzB3Uoa7bTu3n8my2kwqptQYn4NIHSPTMuZ/MHaScv/4KZJ3QgQUc2t5njc1P8SiUiDrl1qnGd3Ove6Lw33di1"
    b"RoH4vBlLAz6sdtfb4rV0gewMVovTaSMFeUlIsTgExfEgtJLRhrRlXh79SVurA/n39KEK6ymKF8XwjShhsJDoY5eQBCGzruQF"
    b"2vOUcvMDOG8olorAkTutWlyWo87ZFe5zFCUk37VZo35zt39Y3Yz6WSY9MhxYwgEQnhmq42x7yVI1unj+5u7HrfWx7rcXu7V1"
    b"h33gj3XfPgNZ23KuC5Uq3FrfXjwa86t3MvjuFymubUFZ2ei0E+3Gl1qS6Uu491hQCjre9k+examN+8jr7Ri/zIT3D7YZDD9B"
    b"x/9CBRGzNudoTLejpINVZWJ0lbIlF6QVwEtGa9HtuOAZl80RViR0ghcKSrapQLsa4YxP+f1QoXu9nSFiiwYWCghtaUVExdZ/"
    b"TqUQOYzKvf5UYF2ZivE3zrS+pCNJHFrp6CE+QjlX+CQjP1Kl2d8fR1sGH3AORFEQ7T5Md1gU4SLzFWr8Ck1cFn3kIzl2vKXP"
    b"pEKdQ6Ee0LI+52PWsMZT49splksSEOJaZg6lcRTwCtJcu2edSV/BQRx+LZSJPhVElLBcPtsx7/ZwkemgOjq7VP2AiuQxxm85"
    b"90GGOHtufF3C+IlQA+24wW3ptwyG+8lU4LSSZ/0UEieikjET9orkR9bwXnlB+Zy/3jd6CgXOvKyzhvEyAjk6KN2uPq6fde9T"
    b"9kdaI0pc4QosYaHAb6xYV/i364vNaKd6l7dZss3d5coxRxGPqoL6ViqoyhlnwrzPMfb9KEgXoAKdh6xsuu+H1e3QXGK9G9N9"
    b"e7ZO3HkV+rSIICrnpDZy2OL4g8GyNUf7m80HB4MeQDpwC0hG+VP6yIQCv0VIToGowK0kSO2yy5ItWX0AYo9X6w82NOMoJAIn"
    b"AC18tR+G5ARi2qFOVrfs47JeWuriyCpg6AawzFYTFY91UDZGOLLCabkdSauiNafjHER/REEqRNWoImq2tYF31iWCtuGIlff+"
    b"oMZb5iZ2niBLJOWoJY+n/cGFdAVZIWCQ8O4VaXOCPq53AzXjbv3zY19u5UvMzR3pik2sq8dG1myakr90zPU2Nrn2L8PH1d82"
    b"W6w9ERq0ZEHrZ9HNpA+rnYDrFOuAqSAiVdKs2+zLsKWiAXzrQ78/CMVPr3FJS0SgsFiUfIL3Q+NI36xUFV8UVbE3D8Vue7fZ"
    b"327Tdf4Cq19FvvpVh9kub5L9QKb8l+JkoKrc3BlD+G7leQdcXtrtarN33JX8J/b1PQILPmXJr/oC8qB5lFTzNrLU5x83Q8Sb"
    b"G1TAXeQZdJ77pwu4e4Rz7EvuDJBG69uf1nd9bZzOQOBb4ZNjRHYi74eEnsln9W3kgHw3OCCbHDi9iIzeWtVnuma/zHixjsU9"
    b"gRPmLkiWIu0mT15lNmHlGqwQgbWVNPsbssU/5o5cOcbTqxUPiVeb9aTVkH6r51Mxe9+rvfizRBIUydlo0C2OOrr0EQ0awyHx"
    b"MvVEmjRTgsMYGnm5Xlr3v9pU1+BS6anypyRY5+UeU2BXLgV2lXlV7E+pyW9r7fwbueS37ba399Ml74JkrtecOdRDut6xn6XF"
    b"Oyqu2dIHxdN8OpWqrG/nfltcmAN786JPslJ18Wp14VzqV48Pm4/b4Q+qymxoI7JHerBzvg78mDoKMJMOehrqsPTCWi9mUWQJ"
    b"t5/vnkeTpTW0p+btQh7FOsoIiigXHsalMxFwz8khp1HOaq6UJSZzmfZj6mx3Pj36sBelYKWTomYw1cLrZOniecNdg0Wty9S8"
    b"zN/0bBP3670z+35OmhK+vS4d006kzX2QhVurhjR4KojSMvQMy8BU0Vyc9O/uOmDOdJ6I0QaMoIggSslLY49clivKZflxnqBA"
    b"EMoDSX+AW+JOszbGH4yCu7HranbKy8CkeJOIHblAHD7+04P/MnoCyO9Q9Kv4PvGSt37e+9dnv3KkNi7rd8uPX+FXr/qOVBmD"
    b"8R0wsLqMsyGLgAPyMb86W4qnIdyY8AGFNKzb4lzwgN4LX0NThkhVOkbpzaG0zjKiGf96nqmFH1/VZHxHJiu73CyuU5fxp4YH"
    b"8XmcNTREqDLW6932o1l9v1o+FMHlldNh7brU0GdB1ryF4Ootrre7ME2Kn0eLm9lpKmjnHJWPWmOCcg38T7mNFRKbffPt998G"
    b"N33xoiDOWTKsVXZrKBZkLGDSFAtMX8WvWIfbt4va8T19wTrX46fGBItZUz6qLgnuTHZKAt8xa1J30YlZWEzyRdjIiA5aIUoF"
    b"+bucKnFulPGHUXH5elrCUHutMfBTgzl/1K6+SSNI2GnCcRtlfA6v8zVXdCj6gHkSWpmxWHvvna1H29qOBG/tcu14BI0fXEe0"
    b"ePqIZJI8goifkrhKF4hevrq72gApFx1UtoBSqZxtHzbffLwxtuT9ar+39v1rWYriJDgtvILR27810M0K/WSluMFYdYMZhEqX"
    b"7BUwXmV72iXV8ha+rGhrCvLcNPjgN8R9VJ0p7m2e9yFWJ2FJHTSWvd/+tCr+uv3JZoaOWuYLfkkquiQJrirNhcRoY8x7Xz9o"
    b"G/BEmiRBtElCBNHmdXcZF3WCgStBawpjagBRSPlMQTKEmNZ7by9+f3r+tz09mOrfAHM8Fcz4BgNmyMvt7eOdOff+odkXrjjd"
    b"/pLdCvpGAUIHkAr6GT07oqaTdNX9OjtJrC/lxu7w2zn+LlHP3XJX2yK84NLcEOEx7J9/IGvEi+7gB62BelIq0FgzeWA4JtmC"
    b"LYQQOCvR+0m5WfVn2UZKRh/G1Wb/sLJRqpvfmwPwri/5Oo3VK4JjiyYbqOhp2iOukpECd31brG4vLFX3dj/cvadh5YvRW5l9"
    b"1DvpGyw50s+zEDyqQtTqt0dVth4+FFTOommPfWHUFy8rn21QXKx3f986Et3rnfl9/PPqNaroR+SjIgtymxqomqKCGQVovOdG"
    b"H8G333zv6YCvLHlonzFyO/+M91z+RKCww0TaH7nq+RBXu4lA0PykrdWanCHJPc/COycaqLNqynmTBavGspYYAYgR27yTD/q9"
    b"dqL4w9vXrmMopvw0UHcaClzJlzzSmXjLzgZQvFukbAAm1cczsPl4g49MwKoYBMssWyVzM2KylDU7Ix8yoAKNbLbPMyHfMRmw"
    b"HZFHOQfmWTxmvEvIqEYFUZpZwgv/EF2a/+kuTR5IwgWSdr0f0AfPDN9CXjoV6Bnf9VlUdCeoE4v6ZQhnmeOBI1lF+izjkT3c"
    b"nUEGVxRN9RWsx6OdG1X7DY/oy1iJoKqySVJLOF5Ei9nZhDzNHK4u85ws7YkLKPKMCrS5FxbE6/mVg/uhBcJ8KpDVUZ60UKdF"
    b"gjlBGNVEY6+5J00H9UokogNAJABNvUjqizEmZPOOe5+nq0E2z7CWong5NHd4xxyx1jGFt2BYoVqVYFcOWfajKIWnLn/NUJfD"
    b"TOlad646P2tmcRlW2+Ll9vLyx/XDw/aOKHEFqDwIJ5CzLY9/SFc3A71OQ1vTiZwa6z6VWWVSnQFrs/nnbv3BB4Yq91441Ys9"
    b"OxaiBkyj4ekc5KjAu2Su3eP9w8CSMVD22hyXB8vdw6EK2N++zE+Wi5Va5wnh1lHAHWdzrrqZwM0yFgkypibnxKZcNdHHesKt"
    b"0/MZtViyqHO5huNZfBVW6HJz8NYLYQ6UVdYvBS0i44NuTQ3XMnL7OB13xf8EX+FMBFoft4z8feqLHEOBv2A19+zVgYP12gjG"
    b"E70ypuEQW3YVoP3lVpfFkJHk+CGt/WjJ0/u/xZ+EGj9y3Z8EyV83D8nAu12V6b75OfkwiyZeCFFGKVdHmSCExpGqMaKLCZ4Z"
    b"71yu6EDmEK2/jAi0eDJivMPtb2CUU4mXWl+vonO/Iegq9vbVedKAbNE6adGIWJpMFXbYwHLa9B0k8ZbztMgSTK+QoHGumJbw"
    b"StLrpyz76+eIzfiFV3LM59s/3m52/bu3H7w8YxADNQ8ko6QCHecPvV3/bXW3sRbReNe6WP9V9N51SBmGPJe4NQ5Zxo4UUigy"
    b"uLLU4HJhVQC26X73yizSKb9KvrqngzQWNIoSezA0VVJBK8LcqCqC4d0K1TMYKR0GKYhAxUr2crcl77XsgFFNEAZI82w3kn+I"
    b"wp4YQeDr/eruJ9s2E6LmNAGkQ7chEShsQJqMQV2F5ddWj1ekBREzURtBJRP1pfN1uXCiV3Gfeg6pdhp7R3J3XQKZzGnsU/z2"
    b"5WrzOW6vEg7Y4lzavh/DIcc3HFwiX2Eo8GH7jrkc3PBByGS/HtLYxw+fw7KKMBHYyGR1zI1bnITRzzBqMdy2p/wPkb4KAiZd"
    b"w5110JxDayALJe2bRhsgsdZAqO99sOpWsgwsHL3yGSKQ1dc+f+1ZiNGTeISCKvaLzXD7u4Qv66B6yQPVCFSnErCWAGVBVEtA"
    b"fOJdsyx9kHWDUQhdAoTIGKBmGlO3qvvdP6a80pnD3eB6NTHtMU0kmypXzLptfMWIPVPFlIfxAm06CqBwZjquUCPNkQbb7eMv"
    b"Nx8fb1aFeWJIpIhmzA1JxBJ5QkNBZz9h3bIOsp4wx2u57GSs4d6cUYFGNlw93/S+oj3UwwElHNf5sqbDEegWELLvBZtxKE13"
    b"7oo2tr3YRu6sCLDyW2zGpOa6mDFVopkJOkoRSVlekRz7OBOeomgFKGUXlV/ka5WtiXXtVMLQwooGlchYW+dUiRXfejhaqt64"
    b"B6Uob+0f4lxEtIqiNTaaUFc5tDczLYIiPYmOr+lO8IlBGU1M0s7Ng3svaigWDOoDWlQwVy0B4VqOnwEGrQHFdn7MfCrFszxv"
    b"LTvX/v4q5uaShIfWRuWIQB5fYcjieMYEiZSZ2fp4soBc2X+wkJT5E9FmYlphXXwfKVx/vly7UOHvSp1sEEkBNEUUjmvqCKoB"
    b"erQE1H6BYEbLO2cbu3DzcLyfUkRVVM+AIlEVIqSG5gvQdtM1R26z7gv5x4zBgOuGJAxS1UGihoScijRJuV5kkiApVTiou4hA"
    b"ADnj9XFPlIRIkZTAfKQA5evviv7cBnWIoQu9f+OJ09gsX+DRBdAGQI2y3FLMhV38iBswmggVRIxX9XH88xLJHqmgwsBNPaUq"
    b"2Ethv98ybbfCcXzgXqJ3oi6fPHING8s+8Y59Rh68s5i1r3FRPAkH9foGv31qdRY3tmTuAHt7yTMqqDAzqc7RNw3dCjkA/ACe"
    b"l4gSAdcZH43/IJuP3gNPUBS6UoggaldVH1WtCYN2BEXY7ruyYVGYgI2P12yieA0d2n4HBRkw9Kmu82X4pB7SKAk/P66xWJAC"
    b"wBpKp4Qoikif6yGjcWQ7Z7IA4ldbAa2yRM5F6hKqF/cn5HFqGxmShPPOmkfUQn6WB494pCizX3tGBWZhav4yzbVe8TaGQk8G"
    b"EUjs4oQfcOT0dBmpzuf7zlKM2ZOQWUozskAoo2UdPZHMmrU4qzbmUQmwpmd10CCvANdXb/Qn/hTchwrrGJEzsWEejmsme445"
    b"3n4SyL/YLvhU9AMR3Vth2aLK9jisjyrEpYNqMgurgmD6fX1YLyE6mmxh+KqNPj3L6JvoEhcO5sNXCtpT4+ghpUZac/p6+2Ez"
    b"vN4KmJ2lggo5sVQ/yz2yePJ9ojQV6DZ6xZeFKaLBG3gXbCoBJuEef2sJl2JHBZU+QyXnyN/e4jdue960p+gFCRSBKHIOJa4X"
    b"/1TnECQiRF016gSj/sNACYY8HQmEChF0jEBvpIdQT3Oh8JVnnWZAPFEHCKBL9pO1NN/FkgoqyexXlSYeZ5SlCvpNUIHML5fL"
    b"f+/LP65XCQJtAqWBloMKfBgr82UWBpYqHtXrn1QAlNr1kkhMcfLuO/NSneaQbGcpSk4pwNlRA4nPIitEo26rkf9cL5tOlCkx"
    b"MyNp0wlA0Jwtm9BoMdz59BwOo8IZOZaydgHGkp1OxoWNUMXsls+D5NuaauD54B7ko00eAmBrfZDlscp4wCL/5LgHv3lXyI5l"
    b"5IinpSGUmlM8Qovnx0TcMRpLZ2uc6eDhrN7bgtjilSPi5TG8oaGj0OMzKJeU/5Kg9E6iquS/TrKgNJUNJCNqU0IHKbDU7cmz"
    b"8RyTVBC1cXk6inJ5dERgrqKWsVneJFW14pv7ytal2irIy+3tvWMqtXSRO1vKd5oDpw+VVaj1mea9oFX63L6eO7dCwSb3fVXq"
    b"/Ak6p9QBbx7jMi06ZJmYDX6wRKY6Zk0JtvpBUsbH5owKJOZb1mHx4/uE8nVF03BSzA2ICruydhZWm9MtmBB15PYJahB4eNt0"
    b"jMLLs451PrLkG1N5zRsercEv2sQZ1/WCpvP8+BWOrzubaMd9wnRdMnw8cxIvXJ4aMumO65s5kh1OubO5f6pK6cKWaz4ksDTz"
    b"/vlxcz8lmY/GxP3mjl8GWXpHJQav0saKTujfDKugpAyM4owKrBVZ8Z9y2iBWO3XF3cXtL58dK2hftRJuqcz8JKypd3HXZd6+"
    b"yJRVFi9+Tr5MZmCq43mCfVnmLe+wHCvjZ0EWQioQWAZdL4urWxpCwjgokWCQCljLLJzP0NqQtBOT57kJaQrkM1Vaze6P1+P+"
    b"eNXT8/ptf/toKQbNIYvIAMLhfaZPDbnSTZlznccdL20EUPIgGldP96vHgRzkJ69RD69n9HDY4Ct/Pa4/rHbW1DRneVW8+9q8"
    b"aVHYr8YIdI0s64do/DMW08FgEIkKfa780A2uWGPVLrUokk56xLBBhAyYr6mL9GLOfmBSFyO2wzrKZcwt1Ku+BuoHmRtXRKtU"
    b"su5c8qNnf7GIfnF11uXd0FyXQgEFx5KSHXZnVCA0BnD4VDRbh3vh63DNs96z4K32AcHmvsDMpBqawVNB1Zwpkfswgf8MKmTD"
    b"jEKWYwbQ6OQ7nzOXgz+P456eeOpkiKLZ0uS/nFLrrMYOBMieiKCBUaFKPhtrNVxN/BfucCt1XqvjJ6mYePUPikXxqRpUoPIo"
    b"kilUrXIg9MHI5W4cmPuCHIzRdRRFmkCrpjyGmeEFPK1CxEm0wWO0ujMLdmO28XSkRW3G3q93fYGy66Dkm5NgbYmsMXGECKJC"
    b"fNzsyMkM4Tk6mIbR1dwVm0sH/TVOB63RlK1nTNmZUBQ+s9zCVbi1K8ccBHfk1F7VfMopi2C1u3Qf5zt7IbL3vW/6TgW6XBgY"
    b"zD8lnvgoFNQxTQb3+L3kH7/e1qxJ0Mg5R44IcyUGtxEBMrhNkZasuhsyadfpvjAwXOLHi2wSzznNjr5+7L1X0pVH03a9Ga2h"
    b"T0iqoyzgnIuC9mG43tjd9eu9jdGm4x5kdGv31BCiQiP+wLPCgfl6TWoQKdfpi3MZ/Dweldvt3X97n+DQycxxQDg3kM03AncC"
    b"/AhkxZQN9J/E3LtQeX1Y327vV5N/y53fsOxfsGi9stpAB5ucU3dkNQFmV9cWnFywDfoiiSBipqMwqzF7bmjJ1af03zIzcV1g"
    b"ZAOMtTKj9L80/3Y1OQarYeF4DI2rpW3sXTaLMcQ8RoMYnqNU8lltI5HX5WZ36Qzk+7v14+0vXlfgcewT18wE+mkgadnr0xCX"
    b"SX1GBeaOVV0uLjtmqd36rlyfhCZVUGQrtyR53qZKkoR3nQ8qRs0b4gR6HI8KLPEoP36VbPqWiPzKHKimsxJ9Tk8GdUkOPbIZ"
    b"UEFlDZtcNDbVMC8qjGyRVA0JDRbFr40RZrbXh0frNNu7ByTofzAD6wPNRBCHZQ9yaJhj/G/YnqsUL8pmygstz6hA4C5s4O2/"
    b"u7LNOv42uXbNc2FDPbvN7QZ3fDi06+cZCqrehUKxiAtqEdmGKww1/+z1H+D7oIjwE7R9Q2mWavMUXTYc2yX2UIFtgUgeq2Zy"
    b"LDjP/Efv083UKAOCBgSF1lODvhzUZfmfr8ngwl9QJfz+8PmYVPEL/5Dwm6Gz+Wx0dFt9L+ngh3KjMWjemKWCiNK+eZLFFA6u"
    b"4FD13KQVt3I6JO5+2O5+WvcPcObkepsvEEiXVKQ6za7gTNnX6/Qm8/YfFUS2bHMwnxQdUGpAqOJtTL0mI12szRSzHndLGLu6"
    b"e9js7zcPvl6Oh1M4ocj+a5ameDGnx1NHhQKfKFDDpAZLlgT0AuqoiT9g27Pqu+ie5GdXI3DduzzkE644AianU+xiP1QQ1Wfg"
    b"3mCIXKscikKUCg3I5qjKzWjQUOArGErFw1TZEo2YUisc3QUUQoHTcCvNvA7XUV/GV98XpQRvcxbAte5p+Pvh/MOjxXAh+HsD"
    b"sL3Ym6v1n1crHsO5zqlAon+tSbHDjGk1zOq0OHDbl5NkroR3fVLVu54e9oeK6ql0OLqlPGuexF8+OZpkOTVENPrH+vPQjhFt"
    b"mFVxQngXkBSJ/gpNZ9nFNODJs+rcxv3O+1P+iDqPNxVETbXSl6vZbN9GBcnn/BVLMRBUo1egiYP4m9shTYG/Y8mg9MT2bQp0"
    b"Tod4yOsQr9gt473uVBAFttiFTFZ2zy+kwKtPeB+PWgC64pgYEiDm/4sKzNXRLJrYlK2E7crCAZ0XFwRtDqE6u958Hn77xKAj"
    b"eQhtXW9UULWRts13/Eky3IbjNfDW2dIGLNkku+1q7WISfeRgdGGW/BzwOhVN3FSxYa1n/gn6c/KSFQ28ED29ZcnCQST4x7VR"
    b"ibZFT8Al+Hk5wwcEHc3UCp463FuvvhfC8guZf5bnPAjeOVJ6+i2YzqhxCVKva7P69r73ou3msppyQYnxpUJ9wZp3CtQUya/e"
    b"gk9V2JYA404MP1uA45ygocA3F5W/1USdj5UK9FKjeVGeBYBpAuYTxjvwEiTj/DElVYoyig4uEE0hAVZDw01xi/CpLXgOSFcE"
    b"SDtXo2R9H1N57J2NQYx34Q9C8Che9ycCFesTcXLZ9c3j521Q733LjN/glndOWDWrs/qPv775x8POdo+2r9+luTt2MftlOHiL"
    b"+9ypMm3526B1MZrAirvIl/JmRnMJThePKzqcZRd9M66saZb6jVg7CrRAKtB5m7vKNf6yFtbLvzimJNrvK4IIBDZXPtYKuXxh"
    b"moES+NsF+1F79YkKoFC2yaS87G+2lyvi984AdQBkGzR2CzWcPvl5ZjZ48QvH4zuv4vRJQ+k2X+F4CgGUda3T/gsU4I+b/cOv"
    b"7phNhp0Z3ObKX4Uyi1us6H8O/zzv//r/x9y7NEdyJGmC9xGZ/xBSJ0Calelm5uaPjsMI8sEiZ5nNrCSLXOmROQSAQFZ0ARFg"
    b"BIBk53/c0/4C9hxKekT6VH1a2cO6mrmHm35mauEBIEv2wkwqkPa5vdX08am0bnxtSy7oDs8mu2z2tHs+MsUF7a977600vobc"
    b"Y1xg6uxWDNigu050p+fN4kBpuLD5ErY+GcLyW78YqJTafSiYuMVJx8bmidxaZ1e/GHEVYsp73EdAcIGJjWtpZYHquiz8WXa1"
    b"3PZs8XvWX2kUK1y0CSr0lHXIHLYO8UYVoJQUNfGMxiEDej8XJCxeRxA/h205sgAuKJunWghlsJIvwtYF32vx1RS6Qeil7o1S"
    b"t3/beatU6Ax5KYG2uAjbOKX6scOn8RT2pF65xvtQzX3LwhrzDQFUNzGlab7E1HgWeC44sMjchpEb1HC/+9wGlduJwx6kmjOb"
    b"7cNW3oHaEb1wgcmPe+pzS2ar7hpkgih96bhVUobvGGhc9WmaRh6LkYKJsvmllp2HlgtKZFIP3ywmn9/aB/Omyt1wXEcTAYJI"
    b"l2JRc+97lZgitRZyw85mzAURlZs8DwmejrAt/4hgggPeq8dUQgIAC4glhjBO8zWmqTqh6TLE8mVUmyr3eIhSisJYunMjLjzl"
    b"OKS4oBvHespDhQVeyGubFDs2W8rEVWBriQZ79DUacT34BkNB+Y9Ffj2oIeDGV2sUJ97HrnKBY6DJNX0cSytvHDpiqSSTqQ4P"
    b"FXOaenLWyPtWhooOzEl16DKNjMPOtrS4W2ZBLII0UG2wTuQeI1edy//rFvTl8vo6Srrh7ZcISOmWpdyrfbXwsZpCrnnLm3eH"
    b"nMlehe823THpOsP3ZG4542HjqV0OK79716h/ufdqffd8xwuYNd19JBfY6oB1+kgVuGTaCesZhWDp2NyeNK92eGMu1HCI851k"
    b"UbFgAuusWmaK1Z1hhdH7Y0X5H7/9r/9FtyFnCc0RK8VCiXi1CDgpRA6LrXCBD5acZENNcUREhVtaKF2AjR8wBycquYRNenpM"
    b"LqjxqkkXvof0+RyGRgzTRiab/ZFz89sv97RH1i7bZEVv0z5XFuJJcxBOs2kzBptxosfKf9GC4iA1ee+4wFBxDrQLPSWWKmi+"
    b"p4FuMZK1eHo0Bm+0RBRbPOcjFdpm+4UeXkhSVh/KOtklsk5yGHoIp9OHAj7S+dhSZxTOzxAjn4nJuQrjY2MjmSkg3ZsLEs/f"
    b"OHrq5v5ysf5rb97xGb4nZz+SSv2yWxAvu1MaAiVCDFcSjQu0zYWOsjBpJB0fTWcSngvYM1geQ5nisY+sExe9NQaFdFegnp1m"
    b"P6BmH+CsXMbk/EVf5+pLRAiVD0ZlGc6xIjy5jNXs5DZdxQowS8Rss04HLZF253tWw+QpLEUr3R6D3iW3XnubO7JW2oyRfDKx"
    b"kGGlUMg7yAVtPmRiTBN+9c8hiwK0UkGz9Ngun3BXvJIHq40Hq1th5aNM0ExT5CB8vmlGStIUj+tSpzqsrp3X5/5mdbm6Wl3Q"
    b"rTQ72We0Pqy2nXYub1rl6hByAdVKK6a4mxaz37bLfZBLcu6U04BNAaVeM+s6zso9ceUb3Tp0NXtOGX84b5ufD53AHjKc7E+g"
    b"r1kE63tf8bR75J4vus5eHKyzHH0JO/zJHxQHXiVKwsEVSppbpxD8NrtenS+3bjs6Epy/iAeWt0dwgY6D5xLQb/J16EwB6ahc"
    b"4OlXpeXbLdrb5WfiW16td7fL3lAO0ZsyHt5tFChVfqkTQDmSPFNAwlipc4/GRNIHGCw+Kbl/LsyVC0pXTuGxZt2gLY3ajz4Y"
    b"8DwovwmQUPflbZoIhGwTpn0eHU67AjGGldGjk6UpMwqvL3cYkrZ+7uZjZsaAZAzOq9DUzgVA3dpMTd6TMNypwAUaWTobOaEO"
    b"7HqsHcMbdnmVjdyw8Fzfq586NA4ElI/jqR+iVcQGwwUlnPpNjjXEMldxGqHkHaxpOVS1DJGNBRm4OSzpIXE1l/Qg+9CiCiK0"
    b"ebBPc0Bp2yfdhialCn0BVdYX0DyuHEnQah90wgS2AgfAM8Ao6I1ScZ33ZmoJlxGTGOMSpZ5BUwhxXQV7LijdW0WcujFqZDe4"
    b"Wv7w7q2PwxUcLBUmJDGBxgusmVKStjsvuCeiwqiCKhtV0Bw0rAKtWbo/FWn6XECGKPl0PN6uytFqQHNU84A2mWdQy2NY4xjW"
    b"sSWiOcrBWkGsMhdEdojm6YXWOIJBSJO7xUJnGxalV/YoHBuvvcTOPmoEtSt7wwW0aZvDS3xqPaKwcQUHPBn4W6jaftxiqOFK"
    b"DAU+Xaho5DOBWfC/88VZ/K5a02l7t3rYnKbvaQ7tF3kNOVF4DEumqcDzMrsGyp+oUS6gsoIqh3Kkb7HGG4wJynyfVDrrJEp2"
    b"qNn9xbrkGZqfHUQXAGISlyRxoMznZ9fL/qG6Wl/87/XlatOzOV4mbuIawyaZoKznZf1lJqfELpV9HIySD779uAWBifKgNU4f"
    b"rFnuajOvhStCBUbe4Ek4EqXuGVIXREXrTtv15qZb9dfiJ/hkZi6gxa4OHoHhyyHhZAqb9B5GJrBY9ovr9We5tA2nwXz39v+U"
    b"Js5TD3FB4sZK94kpu8uLu+FVnIn0ajBVhQuiiys8es+7uVtceHPCw/JyMJDdLW6ppubtYk0JljKeV00biIbCCyxMUHkrJqiw"
    b"tHTepAWMMn7uJfKrhSio5Wy72N1tl4vzVf9YyQZGMWDDe+tIn6qaf0kuQEKpPY3FKxlHkxWAC8oWQsoawXqeLqumZDDvFG/C"
    b"DJaorBqCfVgubrsTlLZGH/JIjOJ9abedVNuNfcTL9/0Lta9/sFxt4cP8Vd9AtFhdPNtNj3AW4aKchQYrIiywlkmyAnc05o6I"
    b"LRT492nmRgwnGImIDs2wTz5ussnHgkLmtLE+y0oGaOmQ4YLukVbLE+W3hX933q87DZLmzNFgzC5cUYmZp3+jx1tEjcFwyGLS"
    b"QLKL+eLAno0sFDjNAI0YzKwWsn9eenZOf4E62nYZysRQ1l2QBzoZLpSH37wT4MP3P3UdK0r+ZmxQ5WjCWLMCw/KSYBiOUYp3"
    b"Rv/gbo54cJdh8HBv4sJndoPPbCagaLnyqOve3fbOspVK0mzw7dtAABg3FKOWdtEzQcYH5adSXgk1To57PtYwcBg61x1N99vu"
    b"wr1ePWyXnlj+MlLImlD/4v3RRUp5CU+LH/dXAKkN7vgXMoVZq8YCjMUM6EaOXHLZnwPK7F3+QvXEYaHA1xoo02pKqOkGURku"
    b"93Ml71TS8gyguP06BWXkru8W2cXijnH35CD5pUXEdiUUOEhDcgt/kNpKjNPBT3xRCaS2aJkK2CkrTKBaiNhoRPq51cUDvIVb"
    b"DK1vmb5VzevqWHs837stIyqzDMBS5KMqqpzycyZpWj8rAxrO0K2Xy0HHWfAP8IRITJDQbY+sq8w7ZPkQVr1WY8QF8sex/tz1"
    b"ovtuxnzuDJF3q4vuNuGcDTkVmsPj9xhkquQPhuder/68bsEhkXtVx+TsPuoivWi9AYcJnE/vcPvTONhvxH7pFnC7NnM6pXk5"
    b"NQiDNwt7pklpk1Kq7SG6Sal3jcsMbcHup7O2kBh1IGNZLlIG4JZptHyR+NCTrKFn4P04L7txPNcUX+IrH11uckB8f1JIC9K+"
    b"NGIkCTH5kg/4wOA5qw4HofkCd1hAjk+pbGQ/uiV+4MW6D5ERAXwpNBDU80psv0ySrd0tui5uV7/KOF7tZgKb37t6vGIZQ52E"
    b"YChJBAQN9oQBvPT7KO+DbTHzhQl0fsaz+5S7YYW03RZTkVvg5Kty680FYlDQH6cl65mAhHOQ2q0AqFNKy+wO2tvzwoT8P2+2"
    b"q8+UMXE9Bk1JkIYdTZ6bz0qvF0r16BPXrshIOXPOju71UhW9aimvkxRUM7fmi0BZhKI4xIxHoE97JgfOHx0HX3fcDil67/f0"
    b"ZTKiBb3LMyzpjI/lF+QDDRyv70SUkq9EZ4GpVEZ39YyCw0jeBl15GkigYB0PUYFC4VOclJ3sQO42biojtoUXMheUsZr/JMcx"
    b"a9xEaPkXYCr/tmVJ7mbOBWURuVOfMgcRQkOHqi2edS01OAtOS7CCWZ8shN0Z8dPi89IP/RjhtBgUugxYCy8DX5KvFcfsslNr"
    b"NrsV2Ti9X6svZWJGvootORpccKQzheawuVLia/XlVvTEUtJx+iEHqQC1O+Ts860SH24XCpQP8sv160ykpYkJmlqgJOOCqMhj"
    b"MzVdD04GVQCLVijQpK9ok4mF4/GDAkc6b1IhRpSHjsM2UHTe9hSdvy/KpJ06bLYvtMZc37HSfcDgT3XS6Hkmg1gE6a7XrC86"
    b"9XpZXXbLwOnFA7FP32HB92HlKezfT0AnbmXrPHPObeSuNi63qYCE9cwtvkhET/VVUYaiKHSnGxmyJRNYIKCHgIGKu0lMLBPb"
    b"x/fJOHzZU0hcDaTiYkzQOIuB1Y2/CwVcX5CJC0wcypAKXuyjdQ90zJN9h4K+vnBObR5pmG67bj0sPq824+rb+ePx1fhOkOl9"
    b"QlzPZM4FZUZ9749jsUjAxQJ6WsFuT6tNIVdkpzGHYUirIYrxbE/61nXnu/4Hi4NoiQg1uLszmK8X2/Pu1UpRD2+GDEcR2iB0"
    b"HEzm+/nDfXdePqx2f9uuNvMPS5d9uukr3bofbOgHzFMODTfYyTaKpYgTD/sNcXLxoNTZqfuzOIPsrgM4RN1YPzrCC9oq4sbt"
    b"xHgQOdjVx7pqY1qIcM2C+2KUkzSEwN8GlmCGQemgDEPrmI2nifPx7qJ8vH9z+XjiSPp0dy4oD0S28gAfKe5KKSCG5wJ1sDeU"
    b"YXJDcRB3v12vLngt5xsBSLveMCAKYjRG1nXCJUFH0mbt6/N+F0w+KxECCNYjyOEdESGpPE6utDAXlE3UeEqnBm/1OlGZLGy3"
    b"dqloCu3AE+2zaHn2pcO7A2+7/Lgaig/PTl0xMcqr6u+e/sPEoDOlgCUHBNWxGlj3GQWoVLyiCZ9JR/GZM2B8WO66HdUz0aVU"
    b"uE7x0S3xs1LC/nJ1Q6WypB62uJBcLmbOiDi/BX3ZKY1GhFCemVeFofjdWi3zs3zYhKhTmRxi1VeOz2eVBM28zvX5l9HR1JNi"
    b"npfi/vcRFlygDlnKAz871g7MNl32pdrF5ZKrOZ62fHE8jV0x+a6o8B0aZEe/yvbKWuxV3lEjHP/n8vGvPCUIK4fibtBjxm4x"
    b"+8PA++52WQ5NI1qBtKWNVA/3vX/t/pzbVtbFYbGaKp2gyjoYvpbYXSWQBpfbwYQGkVcjkXASN6wgYiQfanOc3VCxukSkFiqW"
    b"CWDp/a4Pemf2uYxGPAB8zTQu0Ho+pfVj0kAAwCBiM1kVTfrpGRQvp0IeOXZrF1n/ZpnmXItGUIcTVDIQz36i61yoRu9A4EV8"
    b"Lp2L5m57v4qYtnnzdKYxAd3B9knxG8qweBAi6wDLFI89aQ8VtFgmVscZbt8IgwkilvxW8myN98U/KzaGMpotGZq7rKpcD1PF"
    b"HUfcXNf8RcgEUZFAhiZxr5yP2S4U3jP4QeOmDQQiy1DhUQ7rXepOhd3x9Yg5jX3LLicyH+7tKfykMxDFwgUa/dDtUzcS0v1z"
    b"QbcqeGxym6BwGYub6+7F1Ue/h7VKVuvdak3+1cU6ensZiI1WrBxAgck1bTL16RCfZtyogacM9vIp2TWKU9IzNF/lB+cwGNPr"
    b"A7Q4M4EXR3HicQ5qUhMpcG38sN/NWK1p2Sk3f10kPSwAxtETGqGAvlefPuUA/Dbg3NlItNuyF/SeYXG2Z12Um29w9Jo+Wi7Z"
    b"fEwgG9PdqYjdGWmTubIkjo5/J57MhhrvPDjnZw0BaapEC0qZtaC0Mv/htc9zmEkpSzzjQZVQh44LyoPLYVR2vdLuLJMrH1wl"
    b"krwoxmSreXfbOMQcz7Lx1X/0KVbiM4+T0GLhj1Zya36InJn7LdeIne3dA0xQ5iHVGLJxFlwUP0cOOuRU5QKt5pW86/zf1ezw"
    b"7iuxRFUJXnyV2R9qQlXfT7mO+USVEund5a0R6vwyZANrxOJmtJBRl+1k+DaDp1jUjgWmFJU9XY58illWuImj+YLToF2xk/KQ"
    b"LdNGfCuhoJRbP7Jx663hLIS5yarXOsx6ZTHC8WVlUTu08AZrClk5/HGx/otzMH9Ia4gWFUImsOjLFs+a3EV/O5w6ldyzGmd/"
    b"KPeWOdiZ93WRirQLG2wd8RoTqDKLAHGSEXUdb0xbaD0qE3y49e5OFLlrTqWJU7i2lYmTrlshnWExexve+eIEkTeSdbBXnGzu"
    b"MAhSoIjkeLD64NT4ssBcYMBM0orm/574y9+qlJoxGSOhiB3tpONuOd4FA3i0wusvcnj6BC4uKG2kCIplChLuTd54xRp3e9OU"
    b"vHEWqRbV9FvcLHY7lxcUVvILGvWBTVwQJaW1opOFWZgLsS+URdXOuYDY16r0MiCnui2SVaFzEPzaJAgkE3mOjvA7RxtPQ/u8"
    b"KH2sCPPHlpCF9kiUChUNZGDL7ZVU5BnRlBBLExqXK6iCGQo0pS605rk2ZZowLQT0PFgVUAXkzH+hH+V8uf3rJh38VqHbmWHQ"
    b"q8m0dhoK47ItZByLo9nrQRzleLJ1VaHGU0FBliZjDkuxlO/tOOHxiQRvXGAshDC1WZaEJsgfFUH4cHmSNK0k7c3roNerj6OK"
    b"8+0373wEvjxgtfNoMIEvoKWO3bG5qW/oguYCIs59ZhSvQ1VQ5hqnBcpeciIAsfG+HjcXUN1fNUXpkLPdusOIaXSnuS9Q+AU6"
    b"/9LOOMRPpXWnXNoyFxywmSTN1j9HBQviNjmv4CGQuMZkGH/ayGDeIlGBS1fr4w4FHwQ3+7/WlyvxZKCWK4ByvRP7ZYuY9oKt"
    b"jwWVi3sg/ae3hrlfEi9HAqzZF1QUY66KMrdM1t1TL+DzXu/jJBz6EDQ7DPcaFvCkNwiLsuCfXLkxqlDXzimM++o/vnzFNl2/"
    b"grcJx2nlwzkO2SAvFlAX5US82cEOGXWoAqtxxmicSDdRyHMIgmx7V1IZo9lJg8b8Gm1F9XTD7XHMkdByBVC0kNUzPoBq1BM4"
    b"B52G6OqnHAnI58ehIpKfNsW7vbs/X3kz6cNvF/duVwY2TGnKGpc6xwQux0RlHixjzGKnMQ6WpTDrPZmaHYK0OJ5tz3iSOc9/"
    b"2OeT+pJG74WV4S2iTBCRfD/RaVZj3D3nqNNzXaNda8zS6VN+GZ8FERd1/6sG0r2FOHSeoFAhz58tjluKqRIMvBeOhzUUlG18"
    b"MR3olaO/u76UF4IqYbVT/JKsgyUjSsTSjj5SM8TGS6VGEwcT+PrxOnbC8BI1vUf54kERLz1FipPzaaiZtPA+0LvFSMl/t9lS"
    b"BKm7K69WNy6clS6j4GB1qQHIYscFqSdskPy23LuDuo8YQ1XDdzKC+NgRTrIWh3EkrokF8sdBQH4LXDpcoGNDuchUHtwPcADw"
    b"JmuG4V7F3QVqJrgPxSCbFkxHXGBc/rGRtbZJnO4a89i4wMJT3hR5l8Ks/2mhcjCOXzfnF+lg3t/vbhcXS7qG9rr7eXfgE3+L"
    b"c7nef5YhtD/b2UKDh3zQk/D9u8iGJPUaScAg2P3ZN6Plz3F3uS7QF8Aun+57kvxhH5AncTHb/97c1borgMZdF+AjMKWAE3b7"
    b"1pcNWexT4aXOtDi2bWScBwyXJrfzbwNXnXbUGCaAtQjWRmBpZWEzu2KFUZLqggCslM85Qb5cAA6Ovz9sFw8rMgJ033Hy+lRu"
    b"2cAcJdzRQZcEI9ObREU/zLTiAqR3o6/PRLcGFKtYNw7TqnSRy1J/cl9qyirkAirBV0FfxpnYLq+2K8qN6CMTvKLTaQib7pdn"
    b"6gWVA1MvNPNTLq+XD5EOFIBqXA/9iWyn9BQpciUMDbOWoKx9MoZBDBO9l+jwxVShvb4jJAlpzEbiAtJP9cTFd+BFBg1bhuSi"
    b"kRVTUjjUkQ8yDlZit2w8O2JF5jE1+RMjo385E/D8ilPAxIa3MX+wuKwYN0t9yvDtkDMceeGjlrnAHIJKxoFmMDQOn3YhBY2I"
    b"ER4RWQ1GQVUaLlA22xHFyJ6HSn5FDsIUAGEhfjsaq7NkkHhmsErcQs5Ip6scSCq1+tZRrJPDUsZy6Rtc4FTajK70Jl8RnjdG"
    b"uxFbb3njBy6IqbNfkcmeC6yO7+wUo29oqAVGX+nwaXF/uhqCjNArecw5SqAfRov6yFQl4cAh1/bPxEyvznggSWDzbuTha2GH"
    b"ev8Bi4sFoJBE8g04EMQ4RI6gEBKZCCPI4wwnvHGLaJbXOY7AxuXhCgby9MpZzxUrzBy5w9h6JAHnMQM8Fz6z38cDZ4ybuV0I"
    b"vOMZ/RrT6GB7F/O2khXXtzezTnNd9DEAe0ZwacpKnLISi0XDjfu0/lS4KIfCqZL2N5pJuhu+U/dmqzUlVvoD8Wq7/OW+TzBd"
    b"XnU6zSaHDKulp0aZrEM7w2GCVCpqEwScl0A654dsrUZUxJSvxMoEuo7H7gkGa2gc0cqGlzraa5YmmKePq62vc7Sk35Fab1xj"
    b"ioWlFn+PddBH7TCBiUdxeiVphqNRbWYCBe6fp84Wb1wDWrfcTZND47lucdHDsDlvgdGhBhPVdJ6gVkjN1zhYtaMibWQjxH7b"
    b"9L4Lz/sHHoyo8AxgWsA0LkApebLqONjh1eKainLDdaghNYoLkNkGzESQMk85z2Xsfs4hwjQ1UcrjlE17IzZvEs1nrCgpmz43"
    b"u0JrfLzaPmRMSQbLb97++Pb1Nz/MXn//buBz2a42u9nm6ur3nc60JJMamOx5+wYBbcsdPbw/H5K2iNEGcX99t13cDpGEwtGg"
    b"8GhQRVT1Cvp5NbBWRGZyoWsxhnYGjtKm+2Z4MYXefuKK1f1+qFZ38srMXpWncr8MhfZwAYb2PM+hjgvTB/9ygbLR5T7N8SCN"
    b"aAV7iwTcBY4H4IEQVt6WwQ5YV6LsGMvb/ooiU7aMVSPWkKP0/Fga7w0fFqqtbNH5WpwYZx3XEPupMb+7bAtRiTioG78MvU4a"
    b"8yi5wACHWMp64++i0DIZJRPyRnWEYuaNfF88LD4v9mkMi+3s9Z4kLEX7oA0UsAkFLQmq7DOUWVhdAPXqQTB+sIRIVyKTEULE"
    b"79DBROlyMYhPsztIz2kpRLW5eFN8wJRNPaaHthPmu83sjx9ef//mLXp+01ZRAzQQXKCPNu6yTUSX8IIquy5yqBpRTWzuFdwY"
    b"r8V2dQHtelrPvDE0w/3njaLskYRtc0GZBUvYw6W2FbatDrTNCFro1qNlQRzc0lBpWM7eBP9FJh4TWrlAgfv+wOs1b4UvIYmO"
    b"C8wzP1x44xrQyAzfHPFkjt4tJdT+CAXWO0wmWF6nNO/Pn5KV3ijmlT3SQI1kcLxF6EEdxbeg3rHc+qoiD90s/LJcXQ8hhRf/"
    b"drNAFjFoGaFUbAINXw9S1tGLk9l7ekr0etyKIlPwKZYH7hTHMnPx/dPmYTPrR7KPRJolZOKy8xyEJd7nRWZUI8K0QstD2ZCj"
    b"ngu6cWwmmK4PeBVKNPCWUJNCNTkD6FRe090+VoayVq5oeJkPfMb9XCXUreAC+syM2VmNPKdRrqkVu9+bf0tWycLO7bM/cEpW"
    b"rJ1DuuJJphIfOH8cOfy7N2Oq1M/23z/eL2REZ2YJBZYWbll8wU5WFBfLBd2gmjatYzwXZAOQZc0z0uD5JnNQJBrn91lfuq46"
    b"ZGpcDJmbw1QF9XlFtF65YYIyoaHBRR3cOWQ8+Li88eGHNxTm5/lebmelFi9tn5zIBSru5AGtJFcRl7dtDQPzgQ31FwHzD8aS"
    b"RThQeCzYa8fwMlc62dvPCGLl99+t/wU66e5kPUsbWIl9gqGeEhWQzyfkjfKTuxPYZ4kMYVwIZGG3UFf4WXpioW6wZqQIRRz8"
    b"91QU47PdGDmCs9mb51pwjBtB8S7Z3on5rF3yp5IFzXGSc5tnPSE5nbaoV9mpZvUEf3UYZ+dI1mUoFUHFNs3IQIJkpUUOARaB"
    b"s0Zbm1Ms3i+2y27G/7Dd7Hao+NqIEJ45QeOPP2ARO9vTwb1enC//urmTN+cQo85q6tgnXevuip0p/T9e/0+4nCqInQ4F7rnc"
    b"4mvokMHsQKOOkEsXuehcTxw+umnCDy7Uy6IJg7RCgeqfb8EhpvB9xYMlfladOuviM7CAIWuWSk8FAt2XnjICThjwvdl7hnlR"
    b"zKA5t8C4gDyp0L7I7h7H5IRtta78GBNQii3TuJUYyXZedOPz8d5fmBcL4l7zroY9XS0x/l6uiNFovSevhhSuAJ30/Sr8HJ9G"
    b"zIo1Zj4H6qew6k2sTb4wOk1coSauHpn10SkQt90BuLndOjYakaqZw3cXBBc4Rsu/6/focQn4ipk6nBWXTWz5B7FNmYoOXe5u"
    b"lxd32/90d1omESaA6qsdMwERyguLfRr0bHX5j5SEIPQ3xkycbCo82X6463bX7NwJVHi0wYdbaLVwDskpx0KQB7J/SGsezFSj"
    b"1Y0JIkeJEmhCXcs9S2gqtYU3azmOIgNcqTkOm5x9DuDIbcZq8u57NHhPOKJLbeEC686Dxwzim757wih69Z0JKFuiyiy9MUoh"
    b"dc6GbVkXP8cELptB7sjVlKBa1mBZAILFwF22il8/xm9aoxbKBRD9pXKxiJvu1843/vpYunLlXm9c7tIJN0NCHVNQaoxfYAL/"
    b"VmcfdET8wsuZsFJa/4oE/1dpcl2/4syUlynjMEurNKwzVGAAtW+V1r5ZsU4XCFKY2UmngM+oPJYjF+zGeBMXzD6VP8fptFxg"
    b"XEDX9CsKqLdnX/k/yF3XTevWLfPtoCK47MTd4j/8SJ0H24J52DFlNBD4Q7xkZTmFmyNzU3EMb/+voQ5nmZmUP0Z1OAsjt+9o"
    b"jLlAY4DjwVEOSxPNTjZXVxTLcioPXAXHng9NUKgmP9u50cc58uTXWC/3+1QVZ0G0xfJ8dTfYt25Xa1Z5SdqsxOdl5lzgaqJ9"
    b"qf5p3LrapU7ibSwRu6R5ccPmNIxfHydRPFf7Bs5RMmNBqURRBz9gw2iArYoLIlunkrzGcSXLPlA/NvojQihQRJKo20mQo6Oa"
    b"7h5Kk9+mkikazKRpspk0/MoPa1uGZ3jP/cfUsgbtaCxzOvJTikAZtiKOYbEzLl5eUi7e0h5aUnWePjxL/nxnAAZBy9NCkofe"
    b"xKSQBvN1mmy+jkoH4gBNfEoXazBnhwkwzzwC+hpKEqw946cEUeGo1a76hpbvopExJ+ngbDCWskHCDCvrNyXV1WXRRGPJwYh5"
    b"M2hZFbBJ1PB0UanL4NV4GVz8m0+7cME+d13T3Zm8XYrnjWeTj4EKebyg/mV34lDCcroWZtiwhsnvBN0qs3Vu9ERSosmloKJv"
    b"sPANOu7tXhe+pb90x9kOKXTDJgysOF98M7MoTLKKVinPkffOMIHGpC12ylxMp/2AZi3gJNaCVMTjTXjDyYeAKhGl9MSvmWUQ"
    b"1Mf6pGkLzaJnTwRjnWreQFxbZtAk/eb/9fqNGjUc4cTuvaJNVFLzKD0161JpMPemybBHHfnykKFq3Ll1X9JMVhCiyvHJLB/e"
    b"ZAkYpG6XMsbREVKsccsXh2ObsGmDzZSwY9YUOVIbrP6QG6357v58d7e6ux/ynwffTUZT7NPtmUDHq2160o2Eg+c2eaYxTE4d"
    b"z57LWyzZAeedufaYxRxEGqYDqBvI5+cCU2R17KPXWovMJi2jDqMM/MerJKxxOqFZ491/S5UzueyjwX8Y68Di7dNiFFcLbKNN"
    b"7rzO1DOLHZ4tFhNroyroB87sI0/sFmqOhgLPOlN9ic41OFWu+mdWTxgNgd354/UuevTc3C4u7pzFiuxm3hq0nHXrZ7a57fNo"
    b"bim85f4uikxsQXnlAo0x5H/nD6KDs0UqWJO2VNGp/LD4vLzZ7pXrXNN8YVFEHZL+TFHSsIoXb7JAjBLDyvg2/8UXaJ1NKepa"
    b"ZJBL7F1JiS7RKh63zdcHo7FOzk5lPIs9tT31QmbXDAWHokdPiwk7TBAl0aij6iYFjfW0Li0adJL3ZVb3bzHoiJ3HVN42d9lj"
    b"yEnS5G0KeDdxQWKf7r97rDGy3XglojunulMQNh5vUEUI2WM3InIKz1dTwIxyQZSChcMThmWcL1a/JkqhGkZ11G0Ng2RIOcVR"
    b"BRlXUrS4KSDdwXASoqwbMaAzQdboRLKSUUAvZxSYrJQV7Unvt//++06lXvv4Rnq8XPkyVzebh30xloRhloNSWjOniDHzOhOo"
    b"cSbqQIGxmbdYcojSMapUsuGnFC1MeILwZjXilFmTX2hgErltjIKQMi4o471y5BsvfBRFbRuVzVNQ83fLz4u1M/v/cLFYr5fb"
    b"fctj1bN/+v7/mH37xlh18tZFOm22p7k+WoS19byqH6uwQg+w7QNax8Rqz7xNgyB5lTVdup1SlgSI/lRmAh07InnC1cgRfzLL"
    b"Jg1krFkckneTCieqeaPEc/vt/n7/euZCetddl29++/WFNw7ddV+SzLaOem9gn5GlKD+LGis3fRxqaf/c9BYdV+hCxnSsKlyA"
    b"zPlJLScwc3xwZg4ZgC97MiEpuqz4bttsibKHqVFnoRrVraDVNZH97O5vVpcrci6Tg/Pk/duzNzNXKqv7nE4kb0CfkMAFUeCn"
    b"pAi5Cgg+B+5VDgEm0JVKwlCmYDDDWzlcI7PPG6onNdOFCtXHV5neVdi7KmW4EA7p2MWFfE1Ry1xwwGcHrG2HAPA484QyGVNC"
    b"KhqYs90dBOgaNLIGdaSlAppGrDI7Md6d1XdkcbXd3P/au/86NUeEcWlbhhVkd3XgGtH17G29FPmw6uM0nF6zdlEJwuXpw9e4"
    b"QOXnfq9zRAX6SOcQZsgTG3MBlUXJLAGhJsHiSK2qr1uPPDy5jVTOz667xv9jfbm66L0DV/cf3bP9ZyWuco1qaV+DtiyybunQ"
    b"m7pgzm8Jx3ETcgEpQFnD3H67/qxn7/easEvXdEk+d9vfdhDna8IgZYrpZAKipGa6r54aSBdUE4eoxBDBJTuHgiHZWYQcB3K1"
    b"/hfiaHX6Tyn3yiBE2dfBngAhczsTk9YLJaOWZFPhAqelyKgTatzT4zgHabCj7vHHfdf6WFrxsEV3U3JB9KTQYDoaX/hBceXc"
    b"hFUI4jkIWAX4DmW6yg2NV3MuKDF4XIeJEbHiFKRFzF7p7np373KKl9u5DOS75XYdsPuf5npaFvAxFvOhNWzx8Jb5kUWZZBeH"
    b"sx4BFHoA9WR+6rAhdylzgSriloXim1tu7sNohrBdR6DJBToGisMdH+Sog+/fzzAYCBAtItps1xSGr8qbOSgLm/0EjZ9gwFCu"
    b"0WbkbV2b2fvVOumA5s3x07Gn2CymAyxnXw8OOhnH239DgXszNoCzd9Dtd92QOJLxz4Wt4mHvM68yy/zNake27bvVg5uS1XrX"
    b"Pby6bWz29JPptxLH4GcKPZ40mID5wgwpGjIRI2GbFla/9+lnFoKJEpUy04Nnro+3rJj2lJqevlCIyFqYALIIVGAesZ7IDTW4"
    b"6iUs55kPBU7Zti3HElyb45UySRUFXAt9NGjo1fPvfpj17HWsfkOQo0N1B4gSNzOcDUI5x5op5C7q+Yf72yEF5mrVm2FVDoKr"
    b"FaqJH0JHLI3Zyc3msvuc2btv3v4kXytefecCLFccTZ5XdLebq9X5vazn+ljYUOCilmyyR50W/ft33TSRIh3kky6uKQLPH3vd"
    b"zT+7GX4lA9q96ThoUc/b3ETdRcb/T5nbilw4iGCaaKIyIxZZk4syzJSka54JlLQM8twts5OZ9ycttjf/esrqR0fthwKX5oez"
    b"lC0J19MfncF9wUFa6JWrFZmbFonJXsYwUUda4LvQcebVPwxOq+Xsqpsmd/4sdqy62D6ljDVuSoamKRO0bI9+xDmgKOe0DHX/"
    b"oplzgePLkx8DKsh1uO40sDtnDLzMeBvC5iscR6ct66y2nKCZmVxhHqAsw3bJ4mVWTTpLZtOXcgcdGV8oaHwUv6xHLGI9IlQi"
    b"fLozQ4BuNI6LRWUV2j3GD3td9oOsy0YnFEPTBcAbNOVOO0MitqewVa/TlpibKiuBffi5EDqTDJzhzSsLeBENb1r/G4tCdWqH"
    b"24IY2hA263OSmcBKw1c+evi8OZwLErPE99mYK/omkR8aNcYFZf5NFRi8cyvw/bACG3kEK7jEfFBqRl1K6INfiQqht3t9pqNG"
    b"Oki8CZsLEl+QymSYFBQLUC1A0WFp5M4mElnCQEJkLeRtl3xaG9Lfysxt/b43mFyt1t3SdPqN2LxG7aMnlMxM3Hjyn39+6S6z"
    b"889kH0/cmdoVHAJBy1n1eePvIRzq99ZZLqSvV/j1KqU7Rb4E0stILfM+BO1MTJkx0oiSiE0Vb/5ptncZWluAxtKU0ZGRSnaV"
    b"EQysr76Qr32q/myRC4QJrMntlz2x3HqRJJa7EYCc/scF3Sw1Ob3pkThds1zgOPU50HFvbRmLjnUmKKHg5CNMzxY9BfYIT8HX"
    b"qWDoT5kFYMgUwQV0YFZP8xRQ/UAqa5MKogjBSlx+ZX+7S+hhNcZUddM/L9c9ice3r3/kWM7rzAX62TUki4ZuGyqiZQFk0Act"
    b"+sLCqLHtJo4L0mGFuulKEUdpAIU054ajHNhLjlFtKy8Bb29mgu5FoJrnUPAs2mItEOjo4plh/H3EBDqemEPFD8TR8rlmXOBi"
    b"E+VF5bXUy/2aenk+FNMSFq43H3OBVtGDSVi4i/VfZrZtxpJd6RVMCjdbW6QjV/NGHKdvD+xCacAqOKPJGGuAClmnS+oNASAU"
    b"c9ITp5Mdh+zilFvpYrf6XzqVP6DG0az7FaGzFoN05GPmKvcmSi5IXOWTy8itoozhoG2fy88FUZZ6wr7TDd+PKQOPK6V6s/SU"
    b"w55z59XoS2dmH45Zw0dQNmlxhPJ3uSLl72Q2KaA1hNKI7egUS3ldEdnx9WLbdXLwmvoyv/3zQO3NdmzIK1TVKlCpdNaaCsbh"
    b"4CWA7XAB+exzqlnCb4/FNH/2TGNpQPJRMEF3ENc5wLMoZD7bvsGRMnXU/tOILcLmtbNhMUFpcmraOIJcUftZ7JL5R1syiNKx"
    b"iGf05zK4gkPShD9vtqvPZLm/dsrZHyVE73tjAq1yym00S4xxLgXhHXBM0O1fk7H97a+X8cY5T100vE0+cj7RNOuqH1unN/Sr"
    b"fxYbb3ClNf0xqA64H96nHTZVqAYVvOn2cIgBazoZWlBBJAEIqnmVa3/KV+sWGiVS2eZZlWzevAU8aw+M0t3gyl/ckAn+Ytkb"
    b"5N9TdffrVIZBAECGz2rOBe6/x3vbxV558gcusHktbzdoef12eDk+IWQQw4bOV9405qlTdSMOHL+/0hq4tBFPuENDz05Flwa3"
    b"Q1ZMj+Vf4Mi60k+NaURoMpBFIGA4kLeWNH4u9oELqMZ7Iy+Kg2mFH77/afZHn4Mo4+IpnSI10MeVv4PmLTYfm9FCI+qgSQ77"
    b"eDe7W3Q7bChaqAJlfBGBGexLiWVYEkbJ994omWu35IeCy9NR7VPbrXHOE9VJH6XKJC/kGM45r6ps/EHYEXZwYl9ctnMoaOMa"
    b"P9OsCd3cD2zQsyvKNiBfnLdOy3PfB1cwQWKhHVzHcvP0IGAC2+am6giOFmiWDaM3gU8exu7FEZo0VkN0wquBPPqi+0unxZGb"
    b"pRvM7/pfWfCPcLlOXGAV1LGNx3KxDxkZiOpcPA6VspHH1TiDLhNQ5aRSHtdp11SwA2oWG6HnXEAbzh7tT5CflO4icw/d7jY7"
    b"5apljc+9+ijL/IQqSGGLfhaZoCxy8dosmGG5/tgtpNn2t1uKKk2Zmevw/QK9KcncY2Uz88gwlrD/lzJQ6UJBmKDUkZ/hiW8/"
    b"1nw3K6HA5YzlH2Zn16ug7nx0K0chzbx1DXBOv3iay6HGgJMagqhVxoC5ubkdzf671bUbuE7bBM2zDl9gmmM0ce6Zjirab7ut"
    b"89qTm/2sZi9n+46FbJedfLAVzRjzZQDnQxW4oIxD0KdUCnFhXVs/f9tuqWz7VUPsfv0FdSpOpueyDQWaDO51I8bl9/v7PatR"
    b"wFbLV1Kf3W0UCgwZYerycCBRT7B2knKRevWbDrE/nX337ZuzN2+Rwpwh0luNCRJvtQMkP1edihflkG5c2ChlZa5pShx/LpLp"
    b"c9yafUjljCkmG1jMowbXMWFb2KAPE2MC1Ty3r4l1oOQ9cnEQWk+7LHh2VjeAe8HNgnLHKaS15wLus1ln5LFYO8s4pY9lxtoH"
    b"ZDCBbnKacbJ2ZCJHMmzTxYxxQT7WwD0txQyJNXV8vbq9pyxdv5m3lMTjfz3y2HPcGj5El5mgimGTCeqIpxLjArIsVsdFc381"
    b"LRM0wOljT7jAzrMPAYi8319n9CYQUUoNKHQimBzMmFo1XphanBGfWgqCOpqRJz2gagx64QKyqWWnKy5Cc6BPrlEu6C7o9rGr"
    b"zJc14wJTxCr2M62yBj0PTNCh2iM9D+RPoYdDHHYgwtIztwH/wzPBViKs9wQyQco3nLuCp0bxMhCDqDZhdjt+B7DVyduvGKCL"
    b"TWhzsY7JdMnAdu1jehsMqm3AEJ83+wL9xJ5H9Op+Sw/gsSDPaQ7XIG5UfYAN5rtNB7oZ3MXyoLVES8AFZZtTGCTqicvlrrvE"
    b"ru495wRRToD+2YQ6oWb7QHkya3s06J7SQsaqYPGTzmUPpLY4Q9/eY7zYRTkBg4/4lHmIOUgNqEYfQD0yOT/8EP6qakKlx/Le"
    b"NymjjXyfhrcdpbSle+sjALigzmsfSYtBtxv6Gm8Up8oHt4WDJBQ0h9IolYT3arMl0lOPxvZIiw6EljkQ8uenkI/QiBg+4SoU"
    b"6N7Jbg6lSi/2leouVt3MXQ7Vovf1zLonygIjKhiQUoBMlqfqMDJL0p4N78JzNTsZIg0WFAnqfmW9uaHQ41P5OxyzDxd431PG"
    b"UuNvqX8IvLInAR2CPKW+7XAJDZm4ZkJgfOoq9jQWIZwqIJuKC6JDyEQ8xsv9PZxOTwrVKt64RjTdcFOUOdy3w3w3HMLZtFlI"
    b"qoVQBCOFIrDQChnB8l557txChpj/mCGk+VsUZRO2rXEItS+lxKEyxqjl3hgl9cf6pyLwPeRHLHWKvaBj83Y8NtHwwyHIzcoE"
    b"UcCIgHnpShf3ROtuot4nF1/vpGN2PKQENek65gONqxSiDq3y9dZQlEibhRlPicGlyxVbZlgKadBCop8Qs2cpikgSCv4VB9wR"
    b"3L1DVa722C85nlNouUChIcs80boDY1riILc8Dd5MqjsTZBo61Za3GQ1i5J43x1NwZ+AswCkLIQ5mCmXtSGl3Jm+4lgyrXGBr"
    b"/iZ5fN8SaPyITOXiTVyOvyTPRR8gAoIW+/OoYGbeaNQPa6N1F7wcEx5NcVVTYxVrveeUOmJS8nlhvG0YMBXzFT4jmInADPBY"
    b"P8P0KNixSqd27DNtIaVxMZjUosYycnd9QeLrh/vrBUt7D5uyoJf5WBdlc7eIjwJxDF8bDBieXV/L6y4BpmvIODZjHE2YY8+d"
    b"D7cULyYPmMUl567kush1aq8pgfP4XTIemTduEc2CwTatbIa6ZsAZ7NK2qciz0wKoGKF74CxkrcZHuoMAjJ9mShQsJgzxJpUF"
    b"DKrudLibTL0tcwAldqLMjqOKuEXooNjebLrFd0iZ9vE1XFBiTLd5tudmAKQLmCzPB6LaIg39mLgKgGPzpoteZdLyZpAotF2+"
    b"f7c0A8PLaa6jlBBagI2+NCLyuAmD5+zZBOvPabqAL/8cV640FDjudR4mZJIktk+dcY0zrmMnmQGnZ5TzW0aMSrxFUwGERUcC"
    b"69wPrOwNxT6t+9LUl2OeBL2u6J+o2VcytHFhF1zQRAfDU1azwjxcBWFD0SSyofwhY0FIEpxA+yUAmgL8gEYI+0hGIu3XLqHy"
    b"ICTAtYAbUS0ZLP0jxe30Pnq8MqNecUGdO92TjhmWUVHn0EqONtCzSWtmhPi4eFjmOuLC4UKBU5Za0W5xWDN7FfLcQo36EMgz"
    b"SyhIsjCWQwvFunvyaLlf1sWgsdaLImuPCXLlEoGNYVPOGxYKnI3cyM+N1Xp3u6SBIn+987PIH17jyqpj1v4n6soKiHJ4Vyiq"
    b"rhZVv/nt5v4C7rn1QKbpjDH+KHyVPOdngamCf4iPg1DgOMNuJ3XdkU/K6bl9FZqqGMKs9/9IHAX/DFYHnsFPNJMcjRceVsYi"
    b"I8OHxcXFZku2w6vV4k5eUJ4ykgtKLCjEwVgJNm82dHM5BC7JWAp2hufAMdIsppJ+Rw+VMHr9c44JPM+4CJLPwQqbKrHtkk6p"
    b"0k55fX890f6iIM8jFPiXSSWsvG4gPZ3te6CzvWVxdlo8unr+eoU5DPBq2Bt83rPKQsKY1dhm62uea/FtMHrRFze3151Wdbnc"
    b"HxezTyqqJRg23sBFr9o48j/tGRm9s1+nvbPiPHlOQhDED8aEKpxKqQJtTSNpn0Ylxk5RnibGdIMGpSH9MBS4tVg96xnIWqd5"
    b"1HDgVxlLSvBAfi9TtkVNhgJnKS4zx9GHf/94v8BUjaMAovhgcwRfteqmahpp9c2TupwxULkInt5A9XI2wczzPlT2hLXlg17w"
    b"q0zSznwcC0jQqGd644JOk+EUhI+1ZmrIBuQCU2QvuSjnMZnyCE3yrhivDlkZZDwKxnMgxc4StqqxKwkSENyEED35KbMBe1Ms"
    b"74aNNeUUp0W2Fk7YZImzXsY04GZyqXMZp4KdRVcnZuQdVg267bTa9lH4A1VHDhPGr+7H79gLYTElxUdcJjUukwQtnpGrHfo6"
    b"Pye+0M+p3Fv/0tEHLJrjDTQ4mnse8sX6rrtt784XF38RLtieHJkJbKz+PLUjfZUYDWGv2h7SFzJvuJOzU1+qSDj4NZ5KZL8r"
    b"5xYsWn9ar643/0pdU0OS3bsX3wdvdFId7n/9D+onaP+98p/ptoYdQla2rLFJDOrqFUR3JS3OuwHodIzZUFrnlc58g8Fh8OY2"
    b"lfkGKXpNHf8hrLAJHUtM4JOgzVGqwSzU6mUschrzIiqYHmekYjS+w1hTh7emsHk6wmux+SMeQ1gEQ2HtCvStTXBG96roKvRK"
    b"gx3KAOuuYgVNiHTJfGFYH1dpILVMZy54j0ymyp6f2W0cT9A5ZOWFGWYcr/VlWtAIIY2u0zkf/JEQpuN9BSWUh3N2Sp97BY2V"
    b"mXCUh4ef192CdacuJfUQstfQF6OGLkPqAiDdIVVMG+fFOb3XhqrGEoiGuaR+xRaJZAhTuqriyRBIz6PlAQLHMjGfw3nvrkte"
    b"T4t4S3ezd/fbiz93y+ase/dsL93YCitI+fA5A2lyed/3XtHazd5g8lJIMy6eCj0IrxnSznWZd04HmSq/XnSvqNVDzJWisDIJ"
    b"oCT6Fukea6Z7rJzyMTsJy4a45HHjIvivNtcfF1CCmGNq/Ahjs1N61SlxF8trF7EgtWpxcfZlYIvnHUHrKoXwCihVzob6lBGU"
    b"PsJRdHCBqXK3f0g+NTpNrlfnI8+hv+1zmORBwQIjujziXTBQNxy4IXvfNBN0fasmxBSEVvLYZIItcgENaTk5buFSCMw16FGP"
    b"MIqnqcfi8awLOLi8fq6LCasi0gfvd4N9q9OJuwMTFyPnQCb6BzDvyRETjzHtRhU/SvAamiLnkxSLSEbTV6ILmQlsMy+rL9Wx"
    b"PscPI8WtqElPxJP654/hEkr3RTHPwUnGi4pFxxmLtmDHNKthUTRzLuiU+vJ5PQGseVd+ECjtyklRtO+cKpY1kpaoxnMBlLg+"
    b"HNKatpvcCoOZgFTIn2WgxlMcPEm8N6v1fU9DIWO5A5I5bG0U3Pgo22YeJcqAY7u7qPFl+3bMWPxZOys6I/Q4AG/5gDZuuTZT"
    b"fG6+5sRMv+Dp1QpLj3CBQZ6L51z8LR4pbcrJ7udMFWePnTXlL2xejMTg0g8mzRRBFauhcN+53BF6eZRzLui0kbIWta6wcKTp"
    b"dHLnpZmdXAk37Fgn+/Wp/BUGpo/UaT03WuynKoIKEFe9+bG7XsdFk6krHwJ54y8TdJpXm1Nt47k8mfUyH6/HyaSg8RrQTDmv"
    b"c2gXi3M3kGElzSWLvBzTeSOOHUhK4HVa+Ijb1AJmhkygkRBn0xdzAEXGZtUlKYvjVeG2ZJoApgO1rFxVpywxAanQRs7V8hqa"
    b"5wG7X3dzFdsBLJTC5QKbUCIOmcjk5i1vvuotvsfGUS3DqJ0MWg1o5G23xw3W7A+dxncto/i3E68TUNNj6pGOFQnHV6S1EAtU"
    b"FTknVKo8CQWBJ06VUxm5cQwvFpLkTTEtJ+xyA0yf/Hqz4O1UjOO/MPPKiKf0VbK+R3BMD3zvizUVa3Q0MB8Xn1frZaa3LY5z"
    b"mwqxOlgGJtdNMsvwAgllDkAVQp0ZpmuxcSONxwJBVtYCFfJSiGPjKWZVVHThiJblmEdslQtMt+Ca6TDpoad7kDfsbPZNbgv1"
    b"4b2dIk9XTqQtWShuywU6axx7TGgIo+Bz7gXm39A8drM8lM2156ecLVwR7ssMnn8t1KgeWrZwSwweTrII7aPyuiE47x7TnWIK"
    b"44rsclxgMPuqzJYETdDvZAGavm4wAxBDbP/s3J19FGUWhiKHGEx3vLVyN4LzG6p03gpT1FA5Vi4wNZzU5eMeWWzeiV2PCaji"
    b"O6Ck4ryS5/Ri4wO+VttZeFLTqkSzUY0ZoEgCWGr+EWEk7PhkOF/slmFdcwyJzaFatlS82dhg30f/cfdNoZEYIpl6figRry/C"
    b"WEPGJj9wy3SkaJ44PAtS06opeQZdtLH3qplT0S8ckWOuIzBwKo7lLZnR3r1a/7a7W9y5wqD7o2sM9+p+du0zIna3tbxUlCeF"
    b"4DyNWDCUD+KeUX7//OjWhW5lCA1no3KFkata3BIZlk0Zg9JbmaC7Etu/xwgaKr8L0HQEt8XfBx22+uC3/ztglzixZRzFVqbL"
    b"oDsWMYrx/3b27uyf/nT2nYxicYVaGvDm79BB7e3hXEAqkZZuJYoT/qo0X1FC31jNiCU61VDikgs8Rb+WL++ACDaMtKqxjHoN"
    b"ZN01b/RAnc6xUM+7RKEe1WB2WINZVFbsQ1/7OpkZxsvL7ocsar3J5miVU3xLpdwl5QxiTFC2FMCfmZaYITBDEBhOXMOKEfKh"
    b"9Doyf5OXT4n3aZD4hQn82jNyJ/cD2TPRksKlZIjKHYxM4JhgckpdsvQ6vuYaZH5psgzOk9Strwd1i4C5sjU+i+WelvgVNvEV"
    b"bDBfd3PUJ3z+rI9ouo55D0D/3o/hdfdG6hUrx2d7t/X5pqCG59HocZx5xZRF5OfshhQTi6Tpq91zn+OV0RJ5rt7Vce9skdPN"
    b"Q0v3yWsMu2jQDNKg2aLMLYDuHJz96T3QAm0O810GMKq/MJjmaCIVOLiBq0B/S1OKdW8Ll+0pDCLphxogy/iBwyF/2fPo0+hd"
    b"3e9CPuspkHzelErOW7pSR1xnJmzJwBnV2yW0PuIAcaYKGaKEG5JcAMjG8mxr3BdnUQ3EWZclv7wSrtIqKox4u/nLYvavm78s"
    b"RbReQWICXUKoBxu9zfnubnvfG6oXH+8J8PZvu+7ouN1uxFNQK9hfPWlvkbuSz4A7+c1ApdAtzN39zWYfg0tmnuXnxdqV6Fh0"
    b"T13KrK+7TUgxwPXs9LjPwrIV8tswtKNTZNLwWlw42n/5TiCiAaYE9XQWNgt7xZ+kHsQQgfxwWGc6apzXqoHk9cqk57n70cmG"
    b"nvWX5IRY7s5pg9yPSj+lrXfwH70t75TpLCevFH5HiznzLaa1F+J6O/laTPFddqKPZF/7q6OvC6L9W/DBKMYDqpt5nbWvpe3R"
    b"Upe85bDFrDYr22qkrOUcBu8FJdl2s2ozr/zJqUAMhrw9jCPVVsQxkBkskeQ59ORejvQNeBlyRtYa4Quo8VZyj3wqDPvSx0L3"
    b"Ydg36SHtU6LbiKVM7mvIpPjDePUu/0qe3cvNmmJ2XxWnOUhbwCwWWfXlMTb0NrRjwKrRjpijNO1jL94W/f1MYA6pzOP4vQk9"
    b"xC8KGabEaXLefvsMHahhtak6qn5QHuetfZUDg9Hqy4kV8pEf2louiJRib1DrM4i7S+/ut2tnz5Zhafe0aPzM3bqTR49WEROU"
    b"DQ9sLFmaJTvxXj/Q/s00DhulId+20bx1lscU5iqs0+wdjK3YsJ3hU4a0zVkhFryor3vVSu3j5tAu5zHTvIovhRSZLpGNhZi6"
    b"AEMOF+QNOb2xa/AuOhLky32c1il/9PGGKaWWs+xaqgQ0xexFMbRL92JOlz7SjD+XPp8T6lZQ1Ve0ceSIdXibJe+Nq/5ljQiy"
    b"V7R5aewTb2k7lZEqnCFHB9fop1/iHEVzFGcT0MdabX6eoWmIf3nUlRJTzEtIB3sIa3t9olXgCxv4Yqn9yoOYr5uQNiYMAOPY"
    b"li8TR0Grs87Hs7gwy8+8w/KybChOCfBoux96cnZ6wqJ7PS0X56uBo+Eq9ZZwT/tf7jfbbjB+fPEtB2993HqWN4abh6neaHdL"
    b"3S7Wl1EMji4gK4oLzBNe6bylkjdtUkawSLMbyePkpg2sRCoVpiP/yVGFZp07LF1qNgLiAmfLlJGDBKvF6F1IfETvkHufPoA9"
    b"EAigGPYjJ6rE0XQu4EpWUb9ZXW5/uyct5EXvqllsPeMs9eZv18vuIdD/78b/L4XtYg0u+IR2zgVkzcm+2MaQL7LE+ePxl+Tm"
    b"Va6UIxeU1QGj9j5Mpuvi8ldiGFwv729+o+BQFzyz94DsYxikzlkyK2pGfEr2vglHx9QYQc3YQA07GElJM+j+GgIm3i9czEy3"
    b"AFcXlJBHl8H1ghHKdA/9nZvL9cJ55iiAwv+M9JZ7esQuT6WLSaOCooueV0l0bEU60cYVT+5UFXn9+MwiLnD1kjK6lxi5yjjy"
    b"EZOR85HuyAQ21ifT+Q0up/Xjaru4+xuZqaOUCglTkxNeR7RtlZW1I15GL+ypDGPdGlJRmOvzojg3EBccCAXJVMTzB6jKwHn1"
    b"JWJjqwsZ72LTPb1nb7rJ2rpb4e0v96vb5exPd6v9WucAFgAoV0JnT7Hj+JRzcL0xo4Xxe9dbSeexEXzXh+tsOp1237nuU+7T"
    b"/XPd4YIoUyl2mNEIXi5316uPLhZPbNsFsEAGReaM9GYSun42lIL/rlOylqyg68vZO2EhuJwPjSx8Oh/1B1ZeYZF5CxMXmLwi"
    b"XggWknNQxBm5HlWnZAI6UatpZqw3sD0lFA37hQSxFWa0HkMI+O/95kRmHd6g5SvYeA5mcdKHbDA3xYsTT6l5KgMY7IJJmWmn"
    b"VjyfqSGmdJGDVAhp4kONqxpC0nWn/ogwJfasTE1Osi62pNH8YfDsRQ9nBXoZCOq5fbYZK+FO8OnlJru049h/OYcImkasxOoI"
    b"nKKhQybrB9XIvMgFpRXVhIiG8wgjoFZA2w6CKJ5omkIEIBqtT/qx1idmA0hYn7BhrY+IIAqieyYV/eSN6wSaLiaY8vaGQisP"
    b"m/M3ckFZRGHuWGi+37tX/ZvR8yZh9H7YqnHXNRP4Cs8ZnKBQgE9gC02TUa44MKNog3q/Ad9vW4ix/G9vZouHvuh8GEemWT42"
    b"XdxMYDFB24ZXkp8Ur+5EQVbs00sIsgIBVPSy8WvtYxB1ciY37nXeEosa8fBL+yw+AY5iOWwb8/FZUEv6/BM7obZ6uI8QRJeg"
    b"aEWoQUK9C9+6okqAoz2fGURKKMajWQpslD5msw71//T6nDhsfbVRDmGAIootOExM7t7Hyy0VKP8qy0IQQBCZmp5zgQukCQ8f"
    b"NmiXS5fT4Jwg5JX8uPpf6ZObp3qqORdYoKiwT6pFoC0ap3mCId6zlsfSuGyXyaE02oLXnAvIHdZwsCBhJLWxLle7uwV17Xof"
    b"ZSUjuh2sLSz7Ul7lkyeMJyhaACkqyMm0Y0C1pkz5axclsbwJ4jZEAJ8Ipy0weDdFZpIS3ite92PdvfXi7FyOagtAjQzbqYU4"
    b"S69EOCzitD5kzcogPWKWfA0vLihR+beirtc9ONxb9tK9a3sapP7GH2IyJWSD/XMu89qm10fAAknJUj66Z0MaRtfV37ZLrwAA"
    b"A7wjgA+s2fKnkCOGCaLwUJvNbsPUNt4vgx218RCnjKmht+XnNz/IEBZn0abOqyculRpBUsEBE1FOZm/dq3Hjn61X9x+jJ1bF"
    b"tNsOpGIeV78VJOQ3mf5JKMabJEKBtYd1NQyLlygEgpZ78w0XQA7s48+QCrKuQoGmlV61ojYQR4R2x/Hd6pd792D8ccWa90Su"
    b"oUAPfG06dXoIRMPgbexgvoUXMIMkirQKYxKVrAgwU4XP9ZuNhVPYDNVQW4YLlKy4P0rfqFGBrycr8E8Cq5ydkgk0sgA9J1rJ"
    b"u5ZILLDwMuXlVbvHwnoDJCC8QVdqkOlPdfb0Ph7B8j64EECemykiuLZnVHKm1wj/4yp++BwPNk7PIwiGePMl4pVQ9vTIuy/f"
    b"uJ2iLT1urbW4aduYqNamiR2j4Uoi9NofJp3WxbOMlicv5wKN7H/2cGLWeAP1NRr6ZDss0rAOijS8Ez/JWPikEgkQbcavtpAN"
    b"9zxDkW1hulkskU08HaWBUmRckD/T30zVklhqk+IgVRywa0U7ZjpXJrbNNXh6Y+ZWzlCiJwCWMmDt8koaqJxdTezhnj39nPzW"
    b"4ym5WCVOydlXs4/d3U26u1cSd8iRw7/DFPBhtiEe84OKthi1cHJGWyiD2eJ0txRxqtunYL6W8TwvNRfYeLbx1ZRE7JSum030"
    b"wGZNl6xv3otnJmiP+yqTsUosgSkE0yk94QABiNy8jpvPX0Q/ctPxOD3/4/X/HDkjJDiD02TiSh/PCqcRLqJc5Kuwuw9YdlSu"
    b"bcrq4oJ2LpjCfCDfeRDIRwmHrghFZud6VyAX5FXSI76/hB2aCM2f8v1n+e/XiKHj91wmFuzKxYIFOgdri5wvDdS8Vqo+rvk+"
    b"8/NvhzM/AZzPjI3ZpuyhzDsXMHgb2UAb8GNyQVmKx+jho0ZGqlzcHs9krGNVY9qTOKVu0fuVQ9a4Ouq42Ej6jggMKANbb179"
    b"0C53RrOUOiqQXj1dkzIYI2eKrK/MTvGVmQK+lAvK531yF+pl0Ybh81wQsSxWxzF7v+be4LBxF1MfCJTXeDk5TcUjVncUadfp"
    b"QN+tuqvh8+DhXP51c7d8EQrvtqvrP292L2bffvNuf6+v3bbrY5hezD4su6/+7BQp/1RwVRyY3DufWSWrF7Pvb1/MTDHb951S"
    b"LAd24+v7z/BsKmesxev4w7tf+G7x4JLgVusVuStYAFS43vjw6XLOBaWBUPbq6NzmkLGUN2750vDFneyXQatxITZ09FUlrAyB"
    b"2XEscj1azMLStcDwF+I41ZULbEmtM+CE8Y42w9l335zN/ul7v174cQRNWlz3eK5XmaiOrt3t3kwjwnh7aijoq8UVB/tiDxzw"
    b"QVWFH799GdYb4fgGu+nKHHH4wYXn3BjTKN94m3xZkocIia0rUQ149c8B/cMEJQCQNSIX80Y8u0I+CzUcxLOvQnE1ns+ZLrsa"
    b"f1xQImtYlSm8vYwKb0Nj2LqjaFaF2LPX7sqRzPDZngCWeyGYL4DkrtFQ4EJOGhlpusbGYfixRU8O4j1M7zjkJDiw1YSz0kem"
    b"cUHEZPUMfTsOphvuA/a1tJooo8M+r3sP8/N2skaYhqrg6OoLdlKPF4M7oLlAIwt1dSyN/mHQTuniApdUKep8FN3jiZvW/4su"
    b"9LvfZgsqkJyDKLFfUcBX9TQlljduGZrblaWsxKaihcfG+f0WNOtIu0KB2xBV8QRlOSqDw5vXBeKhtaaCZNcfgOM4NV6uGS4o"
    b"43ZDY4BvtZcUarAFLCmL/p349REK5r1V+yzCV/MrH0IxJhzg4c5bstgBKCKAKkCgTi23NOf7mKGxUma2Lzjz1kBkQZXMtOs0"
    b"ts3N+aIPQB/C7PvlLE98yfvnbMuqyGjD5mWe3iNRng4irKPu8Q/oOlXXk3QdH3A/q17Mxtfbh6V/6NCDqHugvZgF8Sjc6Lcb"
    b"rX7dY+7HnjWIGHu2y+7ddb6gV9/6z30hw89Uh4EnAne7l3emptwr3pluZTYm3ZlEMCCPQFXyvDV47LXOoicvk7MMO0UYzcBB"
    b"SA3lIDravVKsUjdqH7eLG583vgvpieRutUTRyAWqwJ0Mr5ewks1xNAkcSOOARhE90k4f8+P5Hpex+OSlsouePHkudS0Cyaja"
    b"6eLaXzkFZONtEevL5b/Is+cTmUKBIg2nrL4sZA29tPVcZ5ZoWLfZFW0G7Ze1Fc2TzQ7hh+XVdvVxrA/Y5wS9UC8VVTiS7xka"
    b"KQ1Dp+Wtxt/Ti+vF9sZpGKwUlnffdatxtRCvG7LNt3Mu0OXc5jbcw8QC6WGrFR0cXKAUDyZmA/mLLz7X9Wi93H7MdcC5f7nA"
    b"OsYJLfRgPijUQWqT07Tn833S5i7C4F9fE99IXYqff5cJgepuyIs/r66vO+2TAm/9cXkqd7DBDjYur8Vy8AM10hIhX4iiG0RR"
    b"wHhXJcqQ5GmPhD5px9fCBd1N83d6CpHdm6scBd06Rn1BdBOC0UXDBJFzohJjEfelpH+5hwfLOwHP2T24QNvcAyldYEbukAvj"
    b"DAVlX5s7CaDzgYi86dIpw0xQNrlvP+JlbtBZYMAgbeHwzXCFUFp55ZlBIrcxbxfmvo6Lbkx/Tnz7+qcQCpVsA68u6KAVHxWC"
    b"Xvp7US/lHVIMqSX3nyqyRlPpMZF5QZhQS4XZaw7N3teJ0pF3HaxjVujnsyxcQurMFvLWckC8s0pWws0+/O391NFsce+2nrlD"
    b"VEC+z9OwZnBawNFmnnkD6j3175BuuIgylqC9CjtS5ewLpRlvGJfD1mtUvnbqcnGJxVMZno/a4YIytv4mS4j0PFovWW1KpmRj"
    b"s6HApYNVNmV66EC8Q5nnbvTMyd0ap5VIioOvSCTMlQ8xDwXG0doXrdy3dL3NgDOCN2cKaJ80+CqrUUeRQfLU+NuXt2+yJqHx"
    b"mfVnxzvryXwXN+fdq9JXIJJHy6XWhwIXnWKsMFghWbJcKEcCK3FqyqiixTPsVu9fCAU29bJL8KHuazN0T+NOaVgcAdEX0yys"
    b"vMoCmP1RuiGzyl+mH6kErOO+PfsQugqSocCZ9ZpJz62rqeqLQr1CVT0bnqRoHkpwIeIhuJn3TpwZOTm/Gv5nd3/u6oZSlbGd"
    b"L+pzc4v0WuGn1fRU5wJKiqyPcoLsR54iTcVY3uxXcAXJs5wr+TWHZJXknt9sH7ZAFMCbLFvAsPW8kSGO5QkI23a1kLlAlfMq"
    b"0595N3W7u9Xd/aCM8HT+RDgSNG8BzyCFePUoVoegUWLoYkPoE5OU/IJ69YwvKE/KCoI2MiYc7OInxuT1cbvZ7RanOVSNqCXm"
    b"CmSXJg8OxAVahk4muoFL8HE9z6unZM80PeeC7rbS6pCPqTtUHhbrv045cUv2xrJzLtBF1r6qX3pXw07yM/HGKta6K+pu9WNe"
    b"HaILQ+4azFfSyeXv4/CQ/7ja+jOenvX8BOE9KaBrGoksH30llvhyYwLK6qqmPAK6PvgiC1FB8rDBhtYXF1Co5HGvjPMyB1Bq"
    b"ALA6Z68Nq4N+2Htn3wv70iU3cYGd+KgY9e5uHf3h3dtEccKgYc9sxgWmiB+WRz6XKC+pUwCv+8zt241bEh36bPPgYgh9rQi0"
    b"Upf4rCpZXFI7t6U8AiNT8djrPyYXuo9J54KyhuKWqdd0t/CiB/W79ArpA01KsBabInf5/5i8/C+D29+d7F/viaWE/jl6JS6g"
    b"ztm/g4ZVhlc3P060c3LkRiDHg5m9PMvQvsuPSK09XfERRuwhYJZYRYlsVAYzpGJxgWNX/bJddOHM4eng/G0wuzHzfa/pgx0A"
    b"YCyztnZnHBNQfIB6DuXAgoEwFNSH4kjL+Ydl1+SDpzHuCYt/VjKEU+1DQUN3dilbCvM57CveehO3XmLlLlwEnPbQRQJcrq5W"
    b"F/fXTgNw7qgL0mS3syHYovuUze0LW8jddAyYgcBTD+gi9yGjX1TU+S1b77yrhXNPyd6UBcvCDZ+Xn9RscXN73b0+yMuw2fIF"
    b"H8Y5/9f/YpDXNhS4fNLHnm2QB6GAJYALfMLuk6LY+NCGzTtWaC6wVQ7v66MoKoyCPFYu0NkQLF/UwPOzOFfAd5uPK4pqXkQN"
    b"W2jYxJr3aC4aDWDETPWw2m22WDAHPrNmzXvVOxcyfBx1U/TpIGjm2SNjijuLf37Jh8sludcwXCzhE/vjuMNYemEy9TMC4QIV"
    b"e2gOXJB9bgCZoQzjl+U9Us5jUhp7VITy4d3puY24wMSmY3wIcY21fwyxs65GZw8TGGSpq4+7NGoMeKqZ9wqsj49v3Kd/1Eyb"
    b"RudfPeEimJ28YVQXGDtQh2ZOgLTxmVKnKgLs2ROwhCk0ZlnrVZwI//jWW3eBM0GJV4o4Galw9+/f0zUdRAMOZFrObFuHxqyS"
    b"IeshM5ohH0uyMwFYw3R5tXka8OJ+NwQEUDW+u80aNlGDseBMEN2ibGh5jZa9DhC/FVmb5BprQkU1Cgs4fhQzgN5AxwTGRoBS"
    b"JmZAk5BFsYjiIoTrJ3bLrYQGIxIaOOaUhb013kJG4l3acWWHbKtaXhk+UKCBAIUye0ZJtOGzk/esSMI7GdPCiFobHVKjfrJY"
    b"d9jXKz+Qy3OqSZF4MjWYXsgGs1sVDZ5TzNDp/X23q4/3Prrpwj+yB+K796t1p81srq6C134fDswHz8JoUtVljptdKpuALrG7"
    b"iYnA3hFKL3eZ/tY4iU0cXlofX2NAmj8XkxAI6IFjgAVk4pp5MS6aPwzvbRmWz2oqvrUebVHdL7tCXN4VaYt97J2I4IslhALn"
    b"5Yg2w3H0JnKPvPrEBWVi3iBlbRpJXdgsHv9DhSd5wsy4Ht8sd9ebYX04d+7ddvF5tDWu7hKRGQxLReCo6NZpyqg926QzNpsc"
    b"hkYMk1d7zADjotRnF//mijj8XMoYBgfRHBpElatzKcMYhCnzXVFBeNO6u2U+ugPrlSfoTOSeNKHBFcAsuRq4F6U+FAdXjhWy"
    b"JJwK56eKyiDWh5zvEOp8tcnBwQFVxZRadTKP98Sle58v15/9FXYr7KiWKr9xga0ogV2nFnXWAtOb6PcW+VPxnNe4j/VAryX2"
    b"K1HZ8ZXvHFmu5Q5q3LWkmSryFcpD+FW3qY70mzfMZMsBXbarrnNzFqRj8LJpn2hcuzt9M/uP9eXqYjnGxyPHTAfH7bdcoLIP"
    b"kLFEdOgi/aRyEORzYwLKj6zS60ZBdaPfuheFW0LuOLzPwZCGxQQ2vwEmBwXwRmuG4hZNbcTOXMHjduPXvoygnD7FBGWR1fD3"
    b"tYUpPGa14KGz7H5s0Z/bgoaKV1Qi9Cmw5ruTEI6kHIRjqKkyJ+3DxJKfHMUiSjez3DRXP6HY1IwXUAqRGoR2Iabcf1BLJVp/"
    b"GEtvykPYAgKZU5pI7YQyi8750d0p3/80c/UyoluqRY6LFryfGU0lzyAgrLbep9pC1pGWYdJJRonXX65rJe+aL3yc6dtAf3P3"
    b"7xdEkD2fd52komG8XYNDZqgYAqflyPbl1lUhkz47at69p3RdPNeCDvKxxaXdR3m2LEQRneDQSZdN2h1z1/QmXwsKbBv6ZHlH"
    b"9aGrp0+YCui5xuwmGUYhjHJMk618L+j5ELC13F4uvaevu0mXW68COm+Yn80XpZaBNQKbnopeuiruspzS+4Jxs39ZLm85lImh"
    b"DPq7sY+8UI+7wzOTZVzsERO4kiCPu11DFFWANgKChkct5rsR9SFsTFHiMhc4Grpc8yHFaB/O/knnIFzEP1zeZc46l2RNXf6V"
    b"lhwtvsVgrpMhSz5mbjE0sp2zU1mDXhH11sfFmD1cvvyUGULjqm0UkBdlWtmo+pNgVA1uc2iPA7gg7UoewaR1MzNDPecDUxdK"
    b"SnMUb9RUHfI/vHsrdqH2DxSm9sRawd5BtK+v+3G7+BUMXrwVzZt1Ubdl84X0HI7kNGnII9f2uaAZmsJDwMeFmSmGje4YeDuY"
    b"A8iy0eE/rNz53c1np7RcdC9QvxaXMz27uaF/8MGFFIkLxrNwhQIVc1VO+xx5X3ljTijwBIuT+ryZvd77zXQOgk+ir9CospOY"
    b"2Fs5iD7pEu04MkSydvX7D2/fn304e/P9B2ydH3Te8dcKlkPK78sFzEHLCr6bNB2TG5oDVbfhO2v4cLI4HXgl9DVpeja3+Xyg"
    b"c1tg4xpHpaygBmqdypPpdF3SojZb+czRBRyW2t2YFagwKc7Czeyqk433ysW/3Sy8q3JIZhImQ/fURkwQ2c3YJb2k46Y/RXdB"
    b"QfIdhCyOBKFh8waOG20OqaE/Hjb4hEebCu9qapoJTP5tr15SiHjpg2z5+wraUdCwdTaWjBKwXwm74SX6CR7zYYOe+1BNd6ey"
    b"42N18RBaGXMwmo+Q2/V11vohmsQuvXX7RsSyBWCpvIf4j56xYYOMEBJCg4PWxKUj6kmRuOLFmUcrp7lyzia7cqLOcIE9pBac"
    b"RdouGUDkddcXQmMC3WQdb7LuEWzQcSN1ek96PJVX5JigjF9VYRLn/vBLs7RGnWuIIIQLKO1BTXmRiC8eBXHQXKCLA06BH4f8"
    b"yfAgHQlhg0M0apcLqnkl47jjx19xD79dP9xfL2Y//MovuQPNZ++EktiE9oxJ3hYadEIeL76itaOtyNrj97E+Q6iPNECkUXBB"
    b"p70/Q8v+ClFwR2fHprejdMdY97eBOooMVNfiUabxYO6rcmVxDl6UwZSk9yChKIRtcEZELxrXoUJG3HChaYym0ez5qSjKOHP9"
    b"/G7U9od48O5wc/ap3/3u1e9+9zvOpzYLppEB0VZlAo35cIItebPrD1OfBNud5RQuQqWnJuD6t52GuBFVFs/h5FWM64kPra8J"
    b"qQ44/rPl6RL98e5dENj54XC99324ntyBCmZIVanD9Nh06rsVR6lxmNylI2+zdDL/vtz8/e52cbGUO+V1Bg25tUo2Ug6KNiUK"
    b"frwPvNORiXt2Yk5zwAaBywN+3YklBaBRDSg+WU7q3tHEqUHjWsFeIhNw1gWJzk5QKwMUpP3ggogv5WDE1eV29bDso0XZ4BnU"
    b"HpjAIJsuaCfkD/f5gC5qhieNza6v2a5laUSkipfMVqtAEWpgNeRxWKdYw7oEJOcVCjvVZNZdWOEvh0LLjAmorkBZ1DmcH/Y2"
    b"hX1Xvv22O7lJwolaUmPo4394RrXzS0mIk2yzJQS7coEl5g+x/a9D2/zlWANMGjVvkeICKFjZTLkhkDWMvZpZCrPiHarislcN"
    b"XBYBIfDwlmVvCalvFc5OFdfrbcAZzk+G1/uTgVbi+XL715HGSR7TCndWHRd+bI7V28Ql4knFecJ1jJZ2+acc/ce3DUStX6fC"
    b"L5LcpbxlwxeGIzNVOFupp/Tu/mJwWQ9q53ZJERPd+ji52XSPEox2UiyXu+DATUwg0AhaYGCjzewx/8IsIUEDuMua+btOm7yj"
    b"vTOtY7vVtYuavO+WJyUT0mbIdLPFzdDGAX+NWMhsiAYg5G7331/fbRe3i90uYqXj3eSrh8IDDL1DpZEddroNdjrLErwNt/0v"
    b"yTXrnflcEJlkUqj/MJuwB6WuGhhdzzfUaA46htWHbIWiVRj7wNuPQq/lK/SHvZJ6/qKQQUrYgp6tSWXOy7N92u9q/S9LmqM+"
    b"+qUPhpGxLNw7vnCYvOkKM6rBITGc3D5MSEXB48aIyz0d/TJk1KgXlOCgXuiJS7+CQ8W/ZKysW/XVZccnkdQyHle9/armTYcW"
    b"ssuYQ01u3GDjJRhjmkdQiEpwjviCC4zhsQcNkPhvHxyl4gVNze52s770CVA+/ylkclQlhL1w3dfVoS/EjkllzhTLhnbOPGhV"
    b"FfIka3/U/EPO3iejuXB2Ru96YEWhkSQKfOMWCssCHBoGpmn3cKdJk3FcDiyEfUDkiPgyVDR4+yUCNjyIo5Gi+lzcTq9Rf7Jw"
    b"DVtUBy2k0VgrKzNVlHfdBx5TePVfFrN/3fxlmcMr2Yx5769pbPpScDkJ45oLxozp0kh0wAX2kOYnvXxpIDu1tqj2tuFv/vCd"
    b"3DcXCMEFqpo3h3U1MYPlNbwZLGoqjOmga902h98ML6fc6aJfwkKVP/gEm+nv4duE3yNC130CQygYakKLR2TMapJcqi+XQUTi"
    b"L+lOe+3fAouezhxwLA+AE5NBEgBv1iBOlJHLcGzJqjNcJo6cm/TC7Y1vTEBWglYe0KAuKRXW3j4sqCDIJl3LN2i59xIwQb5b"
    b"GXPb7GT29tcL0hLHHAO09FXo42aC0ubO79BOhXQ4EohfmxWcR1X24cTsvlGaNm/dRK1byGrnhyc8WIL01OjFIoHW5OjkAoqN"
    b"O3iuAQnE7MTvwsXGUxCstjNKY+sGgn7VnQXspfaS7YwKiq8EAjqHGqj7wr7n2/Xu1unh+2Dg2clPmNtxGkYm3whD4Q/dCrII"
    b"VfFFJ0ApWFNKRZmtTTqJz1EgCwzOYYM1bA1i6XRGIfEAGEheKN34eijpIDTvM+u5wObPzJCJPTzVguDXbvff3Z87a8P2nkpL"
    b"Uch39+onnXfkacXzoMYg3zqbctRkMtXIX5htnlqrUVnNdzo8wDGMRIZyrDBcQCdb88hVSTGJmZVZo32KCaLKoBzYrZu/7e4W"
    b"fjL3hID9hZKDsny23BPPgDFhKEKa9bkC4YBCxhNAwSg2wRLbr4jBERBYZqdpXFLHveWtBrKtjI0qUZgYdCnsn0KKl1bsb7f1"
    b"z84pNX5w1+8d2J6jyxEj7T3aNcTkqDpL39/kYieCDNtFfEnW6JdiAm3jAUvzFg2phOHY3YhAGoFMDCSVEWKqWuwxdSSZV//P"
    b"x42Mr9xbu8aLIjukV4fSlWUwslEyAT027PNv9d4hz6FsbsWn6j4GGSvC2vflA0BQ8kIMjVBwbcFy13NHChEAsB1GSfk1Ofqk"
    b"3oQ1905en8rf78wBXEBHhf4CU2JcLbo6MiXKSuBuc75dXiy2Hxcn/lEQG+JZ+4Z3xaX1fJGuuPpSXKB1fC9PXl0yDj+3VRWz"
    b"q6evkpNZ0hY2el9PmT0sj4nxaWh869M+BlLhpbM+uBe6U7H2jmYpRx56aAHeFgc0qiN9fDW+xJkgSqjD3ka56ibQGtdjiWap"
    b"h04vDgUu9tRkzZujTW4cWXnZoAZCb3GsWNXwUPfbbqDc+4bOpLE0aT37aXGxcTlccoccTXQgGEIc6y+GZ3AADywRLeXvZQax"
    b"JQ5aLqCjqnzmPa41XIraRSI801nS4FuiATt3ZtTGbTXmip0dF/zIabjqORfQcZ2JVdFxMFhcI3T/SPNqj9saWh4Ef7og1RRq"
    b"IOEj9cfI2jdbDKy5Mo4/VxgzEJnCbPvcQN6Qwal0aAcqyUFqZFaz2Ql7w50Sy9lLAZg05HbOBa4OsXiZvz5CwWog852PZJHX"
    b"+bsTeuOr2VDO88od0forisz/qvubEsdSuWRqLiAGYtlI8qiYHUbfU7A9QflOVC3vi0+exeVpeyKaKfrka7lDPoGLEfd0t4Ct"
    b"ZTMTlcG+42vi0GhKnXJeJy6gegj6oJOVDlTnPiBPsdy+Y7vmAlov6mD7N54GbiJMi3PTppwDyUwNb2B+vz8/fHraTF7yZEov"
    b"QzCfQdZUXwiMb+U+xhRuoMH8kgzjkJu2vGndWwYyLoFk5sCnFkAiOiHGaKKbubVmwmj5JJpNKoeG8/5UDMEl2eXU0WNLHakW"
    b"L8MWbq1MYNjbMJdqdnXfnUuzh8XnVXzl8kZbhuKMUbV6XhRXh5wLVAPs8QcN+gK/0akI66OFuCARxzcEoIn+2k7DoaCzSx50"
    b"djIGpWU/wZTwCabNWPZfH6E+slb50qS7Ss9tNWmAU8f8YUh/m7RoMJCNcPSkHxlMEykcLXtENHMuoHuqFU9z0dNOzNvOCA4J"
    b"hlQVff/AbqF+h0JWFzzgDxDS0j4f0hVAI97NXjk64Z3Y+b76FxdAQS45CoVXtXUpQidUNdBVsVvedHtmexkVyNYFcHTrAsI2"
    b"60LWjX/67eJ+M3vdG8qEdrXnk2KCbie2ckz3HzO5YzII3SpM4BNFjfjWvYpIrrNJldB4xdAUxQvVaTCs6/nNMqrrqYuIq5oJ"
    b"migE/mnarlbhg4+mnQmIc4fFIrVigF0vL0C/CNtzOa5cYDCWs02sK29tkFptSCfnAtvAKdRK5KuHH64ycOvIDxQL+1XwHGkf"
    b"M0ECIG1DDui0w7o5CHhYweWtkhFFgQO8ksczyar/Yqz0k6CrDpvXZPwKBU7HLeVurfY3V1R/pzvp3rgiTv7Nxas4vSgyX+HS"
    b"P7jAoH/1Wbtd4TBXxF3JbHLtE6vWa5btXdo5F0SUle2h8Fm5ccsbb93LWfPGpxTbGMi4qZafizdiOz8MhOdf0MLhRQJg82oz"
    b"D2ahY/3VzwTukQntslXRfeFwi4zHS8i39knZSZ3SCo42T/OGw/q4OaMXmIHG3bKftgCPP76ofQ2ApBnr3FheJes2MQQNZT21"
    b"BnoyTrJx3HhpyEiLGuehZY9u3Jk5Q0HtnHGanz5xxcs9mf3r7mpgBnmtka5ewwlriszN++BuXnIVuVI8m1kvyBYW0hocrxzT"
    b"Oc6tfKAmEt6mhVWEvGJMu9FAMskFESsoqgkQm/Bz2cEis1bYpHv/aJak202hKXX6KjPJGJ2RROrlKz0GWwZme4051aHApTu1"
    b"xREnL9N7U86xsEeukCbvIhXls+kjyS2lt0cVp9Iay8RosBopmzkxYj7uy8GdepteGb0pigl0Ix6Eh0uSkUv1PF+e+TTXZ419"
    b"jqoit08yMfHG+S7VAy3RMRd3roykNmgsYwKfAmuk3dFd0mP8jB/k636QczAaYUwDucnthNxk7zPbPmz55jOMR8PMuUA30ZWQ"
    b"Hj23Jh58NopnOBhyU1xCwj9isnwI44rKhAJfBqXIHa3H+eB540RLb5iBsJlXNUdj9dvOODU8PeB2s5v77QVWB+E4pQWcoojf"
    b"U+l81LsNmTf6ypESQkOuXG2A7VEVua5EdsjxqfGQiC+WoJ39kwuIydQeczMMziM5bpMDuP3M3qvkyOaIce7tBMPn7P3bszcn"
    b"+7DLh9X24/Im23lT4KcU2Se6mv8EGTvdl32qRQh6e9cwtY4I8Xkf4wbis0HQ8qDKNslWSLGNd4vZf7+/Xi3W8vwpx+fBBdqK"
    b"1hKH8Md9ce/3nbqcadvAVlOOAAhXI9sHA+c23WmLaDPIUD5f14Aihrv6YC13CL4DhKgzLdmtpKn/Nmc/EMwHm9nV/bYPtn9V"
    b"yGudzO78a2wc2DhBmxj2+isK1cYwmLD5Ci7VPnNq0g0+KfMlbNtlhXCBVXPQxzIlmUcuc/mU7lVak6UJEu/vMBhmDKaT7jaF"
    b"h6RqfWi09AbOOhm8T+zidCTT+WomKCme7wYEdp7RbIt03ufPNeS1pjvam8WRX0fJaqWVcnzEifO+aS5QrlrpsRN3XBST5iXC"
    b"u25iwnP2xTAu08uwEtefN9vV5003w9ezT233EZ8UEAjoEnjRucCaSOVMOR2CzNqhEMDeY3+yH5FTGdox1mrGY2PySnWsWMyG"
    b"t8tQCeBEma/K13jKIXsOoDq/qolPAl4C2VvE3uriRTl7SX9YGcU5GLnAHBjWyL+yd0xoGcc52jVne9Hzshb1E1vMjzRLyNC2"
    b"AOgiVo0OOBvf95RHG/qF/5T76eMHSihsWE4COwsKbA0L1NVh7p5ojnR5c3O+mT0s7l0O9a5bTxeruxzfUzco0ppu8Dv70J7/"
    b"H35njd/5LEqnDKgsAHaPIN0+9ikm4bQ4AW1KaeOe/R8YSfn1da51ha1TTkaZUgmDw2Ph0q6u7ndDeVJhmXv6HS6ISlpD+3Ii"
    b"WZDqFDUZChJM/YEqdHwX+LHQUxNnXkxBNG7PetPHwfecx2MyATTbAo5T68QVHAY3e7Vgtd51l+RwiXstenGx2qyj/P4QR8Ma"
    b"SFWtfML4GeyXceGwX2xnUi6LDgF9Enxpm6c+8Lu7WH9lZq9lFcCzFWnGAVQ831j6+j6gZCE1dWyF3Qf5Ln9d9kG+xsX3zr5C"
    b"XQocYBbS+UEAIRDtk0MgGPkKdZgJupNJN1MMevvtN5BdUH7h9SVMG2+bg7mHbNUeBTa+3Fax7ZW1XRYAZq3oveL2iomGe8v0"
    b"NMvQqv50lJTSMzqBQx9pqJbKOI5cigt09pgM39tn+zTQ18k0UG2jyEumOel5qYUttlfur67vf/Vp3nyvhYs/JG/iEN3poRnV"
    b"TKf9Pt1k6LR7f6L8aajzxZEb7G0Th5/jsP6U4ZZ9J4xqi4uy7Rdlxif3uutPz0oi10cGkBpBskpaNn+nO1zGyy09fL3+YaGQ"
    b"Yi6UJNWty2y3hqKGTGUoIaBWDHuKg50mjaVydU8BlGjSErvguPx8aJP3zF+lj7agyf64S8kfZ/Fy5YLIzvuo1SNcQt5gqBkr"
    b"kKsdYo8y6YHNRuoebnWfNKFbOcRkeZw712KUkA2NbSo2zhzsVx/xENBKnbhO4iRWUDg3FDhaybaYaEhwwRszufkKm6+cH1CO"
    b"YAujj85guyEVUCjwPBGFYKd3wfk9tUB33K93t+QFuCSrpPIP4MhfVGF0JvIO5QIkFIvm7s1Xka26Qg8fE6Rs41MgpKnw65kJ"
    b"ympeVpNco6LdkV6152Ndb/e6DS2Q/AMMzhnF+T11LbjsVs0ZkQrgRuFLYboTlsFYhHFMG085fF8dPHyFr6Eib2w2e8eVPaR2"
    b"ea14ef3v3ahebMTV4tP1uSDiRDoY/uDo7WUMV2uAC6ydeOpNxNAK9q526aztY8IvkxdGBRVfdIVBOvb5IkaQqkfX6HXFEwOf"
    b"tvECeCcCGAbgDV3lNB07qJsbBW6JkH7fak7xEfGLPTOmwXFs/OHxBTEpbqmacwFlIxXiGzB9ksxGOFGPO5W/wpWJ5AIq8lOJ"
    b"JoTDhJ1nfL0W6qUqQssICPg+7Bbp1DDogSVoQiR0COl0HRBwm0n3DUGH3y93m9lm1+lVPpN9ZMgbTYZhc4asFFxg4G0/uZMp"
    b"j2LYtCuwwwUWAnqfEctyrMGKdgxWf05LGBbnxrrch8d3h5gWz+9JUx2UozWjl+o05O3ivPunG/mjnM0kFDTxgURLhqebTfJ6"
    b"vQ1MGyFCjePgc04B8QlBC7ztkoH1tvTyGLSxrIj3sYVxyQfgXSJCCF9QKBhLzOQb8jGRSbx7pmSAxhP2lRxxryrmLUc5msAQ"
    b"BI+dToCVqJ+3mwbOWgosguLa0aqdUKwxUOthDBHNxis2S233cyl3poQ92JcksLnm+fqnFbnZRglrYZu40T27Ulnw64m9gs8G"
    b"hpMwLGFIJr2638apzxzQJgBVDhBLBveX792qA7xbZKEsQtkI6sDRGhAD9lYGGRCPMM9moesvCAiD2USh2jiYBxJQeGNF1HrJ"
    b"2ZQmXE2bNZEobEUYjQoSJdBanj4gwuzuz3d3q7v7VR+ZGlqCgoE8+A2atlYoMNELhu81onJM01NBFFuhQ82v271cgHROYk95"
    b"Atxgupnd/o3e75ddT4fE8u6EXPDEhhDRhV5ygXoWjUaHyoPiGFWU0wsHV5Goy7vktQxq0LBZ86VheI17VbD6JsfcMy+pktBi"
    b"e+OCRDzH2Z9Xl9vf7okRQf6MGofWkeKynNXovI6Y+c/EossSM3+I2OIntC74pBY/QQ4gFHrpFSUuMN1DQu7lwT5OSNoK8TSF"
    b"l4KgnTfyXOe5M6R+luQi4gJr5k/X0CS8Bs4GzzCIl9XzAVIgJhtHeharZwc07N3b9ZAJFCQEP1HBD9p2XLJc4LxS5gt1zqXf"
    b"hAJ39dv6KZv/4MaAGEIOb/n3NFGwEGzTiIVF6mqDTbeppqdrOUlHO2/faAAsddyXZ5tMUrQZIAma5977Zaio0t4vmeZFNUHl"
    b"vSiVZAoa0QpaHWpwHLzqoUormGIbCCvmAvIUNFOUCWFHz75Z7UjDudjMWA0lp7/t72P5k3xqCRO4EvdHfBK/C53e5XLvkp8W"
    b"EHjDP5K/scJvrGjYLFxh3oD9w333CH9Y7ajKyrh7dr10s+UFzMC8wjFIz+S0msRBJR8Ixz2MNWPS1LyDtcMq0xsoaeYduKNf"
    b"jKMuD6gLWeYCH2qfGNCQy1sMwMmMoyOy5QIsI/6Yw2FSP1uiFOcCVf19sMnnV4bYyhf3MFX62Cfa9PC87x4m9/BC64SLi4vN"
    b"1t0B2/P7bpHdyYeNUrCAlYqS9ekdERT4Gvzel5Hru5OUha/YYN2fVKSRjBdrF4mxlb+iuwnYFJBaWEVvmyOWGm/eJWpxgWmj"
    b"J3cYerHd3NyOITvdZcrqCrgygMTidlLUpyKsJ3/mgtJGz9+nOPAa5MdiRJDK8KKNzwfmKScapEsRblaTsqnzRP6vuL9JRtYw"
    b"lWRjmKruLhJX34E+xwSUkP2uClH5PezfegXetBbKfnOBtcf6fqZ2zYestkhQJnRtggNRjkU4lbtcYZfj4omwS0eb6T6ny1tK"
    b"ZRB/ibZQVRB9BGFwx5jq22ewrtZXy05D2PpKxctdB7u93Agsjhw76qDhBWnhMRPwXr0RMuZ+bmW8Ju6rmfSkoJJGzsK9TyOd"
    b"Rcn+vFmNOE9X7OX7k/PO8k3ZYjEvGFIdzOe+yG8p9q2PMG2jwtpHebT2AXyL2dukfT0E0HDOdALMPIrevAnf2Xlfhma1lldk"
    b"nzLe5lLGJayx5DOV1uFBrrEHJsSoELSKso7Tj/p/uJMKeexLeQe5Ny0UzggFtXMG6yPuxohlvNPkV2G+GkSXMzBjAd1a0Z0w"
    b"oZyyZlytRTPngu7af0YVgxPFloBF4bLVc3SkV5aYwOjoYj+YWiM17+O2WmDcLu2zfLuGGda6f72IjbM43tmaGPq3m/VdBsMZ"
    b"FrnAhTCLxow857oMw7eKr7Nn7JfRr0zBgPScC4zOWU4vHmEfCtt3fnQu0G7FmS8E6Pi/uYCYaZKvHBvpWIP9453QumNtDgT+"
    b"nC21OcI+gAGl50fFk5oCUgtCgfFlyGxa0WKaFr1rHQXK5WYrjqbC6aOnszvUleilfbW56d4ZNG0D6d7uevUxqrAbNupCk7hA"
    b"2ZzFd1TaAuMVun7CBt31wAWlntcZZ3NKrxj89r6EqDwvNeWuhAKX8K1LcZftF8neWbfZ1+/+uCXbuSsT1tcwUulokhCwJb5F"
    b"LnClMp68zwVAYp1jXaY3ZDvl5Hw8oCkAsIyvsuemuZO/psSv8WY8/TyRfWHTPdslu6Qgx+UwVpjVmYzV4AAGERNj/SUCQW3o"
    b"cqNwHyYoMUJFyQEjPTs582NYFgbKW/eRtswUoJ7k4bMYycAEGk0BKkNNnu2JS7uFxm3UONf8k8z0LtVexvGhEkyAKe8ch7vp"
    b"ilzLBlsusy0zqtXz8ZmSXkhR886/2Ba8+dAa2x9GdBsMp3KcFSr3xnK42pFJ17nejO4a989nZ7z0alD9dHb28X6xvXT2mfEL"
    b"5K+pcdbqKMVYGFt6An59vfx1nzEkjW+NGzXhQlFPonOExi2gYYm1GG0oIPna2ZyXs69XpBP937euKDAW6oWl0sLa6aAqAHui"
    b"e9UydzEfyzilGDbZh04/6S1l0xaowoO1rwls5f3wICZHz75/P+tuIhFLwcnnXSO52VJBfNWb1aJreIhWe1EchaMh0+rwcT46"
    b"+g8Go8vfoVr8jjbebs+2YJSGBaNMVL8u2g7y6SLjGDhHPB92HufIcGXWuGWbvKe/FobxudL4pL5X+DV1VFE16ruvKLWv4rrz"
    b"qCevTgMu45dBBZ+w+QYXc8wgiJrPt9+86x9em3u5I87/GwranqJWH94lPKJyBjmsRYWhoxULcCrmjc0Nl6s1Pmghfsi6mfn2"
    b"9U+Ma4KpihWqikzgmHKP6FeCRXzq9ucfgl0vumdSm545mrie6XtPDXgqN64o9SsUaCrYklH05t+tzpc+hjDkhfaQSXbosHWf"
    b"UFSxhKICXHMc7uzaR6Iuu9118b/Xl90G+G//bU4GgvNuEKE3FufM9kThZsrNsK+ncI4xzKxFgxCm5oF16skpHRUG9zIBVWSt"
    b"HntqqUcdXBWG+TKBmqZY55W/CpW/CpTrsnhWCMM3laNEUSx3PMKIhzbmFow+G0CiLDLUigb2T9s2o7dERlA4Usiy0AE8Mq1J"
    b"WAFeDeKCsjhK13ud1/UqphFUcy4oK1H3MY/UfarwXub7mwS8aA4RMETxLWP022ZwdGRAcA/R5V+CbU9NK+Iw0y/0KTKH7RUA"
    b"jqkBsyDfrxYOLqgGJHcFFkPdL4bMxXxcbYao8VDw/xX3LtuNHEm26K9gmFydpQx/xeNgxMykWjpLWZUlqaTqe9cdgCSSQjdJ"
    b"UACZ0tE/3tn9Aa0e9OpBjXQ+4PgjgHDb7uYRAMi6A0mUJdMs/G3PbT5yrgtak2R6pjr8P25MPv2UEpJMbXEoCtkHVpg9rjCk"
    b"Gjccsy5qdD+Hzo0xIe3cWPJ4ZeJplJk9vJTgvCz1CdwbLB0nBIHJS8VjEilA0aFoMCe/gYokeZjyWoqbJV9PCbI8nIOPShP7"
    b"Hu3epwTnTRaspnJM0Czmb3C1dg26D/F+xu7roiyBsvxdzTs/4zxB31rk5mmnhP+0LO7CFsfVupwEIad5Et9mPYnIjRKcEayO"
    b"NbY/sMNQZBghYabjvQhEU1jMhhbHXwJ03m9r+wBe1JU4K0onB02Ei6KrnsvWJynLpDAEa6nIV2kDc+8eL60Kusy3y+1q+9if"
    b"CZcaP6va2V/tZrpzVjIz/t4/Rgh6ki8pnoY/ZyIChKWpYI5VqjbHYwnb1O2gsEvfBOX5e81u14DMQgkZ9f+0geRkjPmXB6zF"
    b"TFeUmJeCNXepVVgIIJhGwgh5wEsxuN6h12Rl2OMWrkAHIby+e7pfXe2SUC9ikBVOXAPvmGimv2PTIk9NrFJIIqzPlq4OEpar"
    b"oW3iYjyFD3OVDuggxaKNnRzupLTx2ygAqv+U6Xpz8dV3VGCIc7VQRCbqwpaW8489WvDH5cajBf8ooM8elSCJBOHzg7SZZGt+"
    b"r/3Bp26bltj8Yg6Edt6MOqBDRtOfCk12kzmJCZnCOgF101PMfuRICe7kd8/ocSbMJUrTVepxJov+abwNc8Ct26OYM5tceBiB"
    b"mCBy/u54Q5CKs39/6rULcJhSIf6JiQmyB8Lm7PPjQLToxqZrGLpWJl4VJj2bNDTxU2j40Sln+1NRdt+rI0MGN/yYQgUkISTV"
    b"z+IU3OuYd4MT2PQKbTn0wEIZc3KsIavmlOBSFpuC+VYAleCkdLADK2/xqsSsGhbpB+xRBxuQXSbp+49Rgstkaw55lUJF5avz"
    b"M3ZI0iP1U0JA6pfPabp1mLjSAaCZ4U3FDKYAz93j9lCCVhR9LasJeSRk9zz1HcZ4CS18f7iF5BSPMZPtQTqcxIATiOCFQmOC"
    b"cqe6OSxeXFTCOnJjNESYbzvW6dIhPnendjFYjsu9qxBN1Z5KgTaIMLqkLuO8mdeS3aH7TEjQbocSqwt2ed3QGpBmp8yo0lix"
    b"u5LDigkNADkpQf3o4ptFmETlRKuD7bL29jenjUyZzNZBM0QEl4tnx9YIdjazj2gJj7ED/x8lZALBuaPyL7O+rGOxJXUdzsuW"
    b"qeuIZeDRkDLnyTvQzzaIsmypoUAJI+PL+NadHvnJKpTEcQhMa5DicjLU8/nyYub9bMUENRbXXGQQhVKM+ygqba/0fh/F8df4"
    b"/om/QOEnKRfCcPm7B6xoIVlVEOySys0tGb6Zt8TbJ+Pz8d2jfXLtte4IgmwUwtWNgBCSSZWcdr5PRO0dAoltFjNWoVScuGIx"
    b"L9Sae0/bh8XV0gHoDXnpeehyv5Sh96gvZlzdI5glleZcbQpSR4XJT98U1Nk3hUznM/5DapyHuocuFfGHQAn9l+MGkQ/dP6x9"
    b"o6WkppTK03QjhYx2I+gX/BOmooGp6FGcNcxF3lwfHpqc4S4S1BsFfljq3pQZtCqiDrCu1IRxPCDvjRQFUQdmbKKDl/mQvn81"
    b"mVkJjcDpZcEE1JiVEzKMC+xRwWzi6OJT07qHpqwJIcSJD9uufxoKFKheUJSVM6vpjtxHv//9adezPRPOpzwrAULcAez4TZKU"
    b"Afu+oKHRcloQHLM28Gq4gqB23rH74JjMgZh97dEhFaT4aaLFyVyK2hDIWV19LvF3EDkK4Dap2S6ntJLNHra+k+z+0OcvlBDu"
    b"pwRfxi1HNv/UeGnMusWT3IYqfHY+p7oPYp4eU4YS7JTWIOQ0U1toUDIowfhiOMWP6t0uMe1t9XoYmF0/K97X/oduM30rel52"
    b"ANDVJGQrwe2dOX1MVYfgBYU6cUJwaUmKPXsjHYJKkjSdzrCepLnJse+ohqQ3ShDppU9d0x+dkza0hv8R4lH0gxWOIKMUxazN"
    b"vNfar36yyqcr2vjUK4W7/oL3Q1vxmTYza7RtfYcl+5sx/kC+s0X0LT2GgiY+5GpeV6VH3TdDsir3p9Xl09YXQvDctSLc+66N"
    b"zaS3WryWr9Vr/dq8rkePXVACgFDPa1bQOCTM1QHCvN9QF1UhMmHMXhEGl8M4TwGeq7T3y62vPIqLT905Q5gE6D9G5SgUrDP7"
    b"//BrsiCzhTOXy1in1oImuMub0EL8cj3kRhSluRQvnbw+x702RUFKgCAjIHoquXbsd+vP/RW8uF55rK5be8Us3NRam2P2ixkR"
    b"TS/LkKqPonOxe5FJaY93U5TUviBJ7fzXSIF3agCWqKqDlImoBvXdN++tKfbtX97+f7Mz9nAGHz4lyCrZVlMX+gMrRaEU3STK"
    b"Wpyg5Kot3vfVFtaS/c0phiX+hlydLmbQAFCaHEPJIMwNVBxQgi5OEadpvmYNu31tAn1yDRR4xATp7jqtqLIysjsG52/f4zxU"
    b"XsLuIIWWFZUabiFZsIKisecj6YIUFjoPhIG3QgrwQExvVz7YxG+4MXU4pm5ceRni6u99mjENqafMDCg0sqginE/yTfrA8wd2"
    b"UBrFmvQpPCWSL7AUkBIyfpTJnebGF825GSSR6O3zdpJmdMXu76BhAaE9nW3oMUwIKn2r4+vou4vv//ZxcLZ/+c3F389K/B3C"
    b"uoE2GqXrdCQbSBhIhKcEa63gs3gc8wDASO9SbxvB1ASdTVTnmZ7ZPQhvcPquHhc3yzv7zl2sfl3P/m5377+hm5GUd/k0I1Le"
    b"hTm5cmLWP2XjXogaPPLId1qu76K3QcgFk7AmhPCUFizm8+TB5ufIx7opQXhj9YixZB16pP7NYV7QgjiZzFu81d6noA0c8+Be"
    b"p9USZl435ui3K3a5xh5XirsuSF2V67iMNVD1pPulsN/CK1xDybwoWlTf7UsSsznYKTdCSMChT3xMamL20nXyh7IthEHsPvjY"
    b"xxY8atDMtZFm+QsYTdgHqqsKOgYke1vD8M6+xotCRZio0Xdck9Jq7AQ1aUTMtgrwh5QgsZMWc26+GpJu3vICkrOTln1R/ots"
    b"F6jHQhcouiKGLlGbtmYijv1Qr/kRAkzUuS9maR9gKkNToV51k+YlhUoBm13u1HjJ7sX9pfrJzvaQqbf575snfg86PLyanGGP"
    b"2C3a3Dtrh/SnDw6W1T6lEZjZndswt5lgaoP+W0LQPoNUHbJTduC3UdlefJgbAN6hBG2SKPXIi3HHDEbjYHRSzHxUiITcs1gi"
    b"RAmyHHIH5/dDhP6TZI3y4wxwLpRQ8v7d0P7THNsWh5OpDDp2bVx5Th0z73viCgj+fVhvnHdrzngs19vZ1h4t57dcOmXy48X5"
    b"+9mr0NTJhYKi37Va5XZ9ac2wxeZmcZa6bmg9hoRvc43eis8xc6p/4ZdN4HYRZsRwNcRw/friu4tvXH1sQLr3SeLWzPD2hr1p"
    b"4rSQRAYt5UgXlQotNQwRLVROUIJOMzFGVM2b1WYwCl71fQev1ne9bz/17KJd1ZHEIleFBco2PZAKIkLhQ3ahhoe+OMEvpSBV"
    b"EOQW6FBP7SCYQlMfFKaBfL/c3Fk12yrzG9QTOkgoER0UyLfAeqScy+TLuZIvpnJMEixXZY3nPNV4iARpQIIl1IwAZqu8T4ts"
    b"gCWOQtWALaFOU3s7zBChc4b1COqIyjHKUtMR7TzcREYaIBlQmt79MLMTwB6YoEMRAZYh7V2j5h+Wvy3uV/fkVr5cbgbt2sqz"
    b"z+irXZeXs+kCQ9kmtenghL62hC8hDpJJlSCDEDgqhYgOiknMssNxR3PsZHa4n1P891MWJhRYUkICoa/G3MXl8+JY1iAjAaNQ"
    b"nHX76t0Zzzn4F7uif1HtAYc/DU99H8vbp8q7JJL7rd16Gzu6pJ8MiOxAJKLQHTcWCWdQyNQzq1j0luvVNnU3J8xIkr333k26"
    b"sxYH3llOGWjmlGC3cXv6JNW44LUbBjFW1FQ/SYdmLCFozLNWmXy/fWp3iti/q6sj+lIioUPXbEHkIWlJLlQ05SvwQRZNiq1A"
    b"JnQoq303W/hIahB89+RC5ValKh6eFsW1aafj3HU2pA3zYPgR29AbGBQ2q5w1hXE5C81Z6Zu1tWLudtNMsneGpoN2nvcZDVtm"
    b"bqXvWk4JpgP/uEoA//nBRq0fMMedEiR25lV5YyrUVb364H082OapIoqnmVNCRgMZe4Sq85IETSV4cCxV0D+nZiPBZ7cgxT5M"
    b"ir+WAPQpZFXt4gviCzF7I6yV9DfW1xfLakMVKWiRhpX9rpza1R++skRX6kMJXeGlOl1i56HWCUGqFx1jFxwhqIEVNg7FJHDH"
    b"7Nv155IAa7oBoXnJIQmPrUMJCSC/Go3bZFFaKVdVgRjjr2JuZOOpXfwBd7Al9ZwSjHjRaQwd3Cihxt2fe2n6PoOiMHceX58S"
    b"7CJQX8fzzZ3ClbLKlF0m0byUOI3iqtQXsPOfsdLWwYF2vdw+3a2u+xzbzezVt0v3vgU3P/MJoeyNEhKUfTUKAuKyAu2K/lqS"
    b"oxTI8Q7PETmh0H9qd3ApSJGdvU0E4ma1zzIwAZlIIAf7QU5RLg9NRAKROFaXsc2rYMsIKckK6T8mk6AaMxU4o9IFoLr6uWc0"
    b"9PQSoBSp/A02VlMSHO+aLYDi8ESpfIEflLQAUJhaPYQBSowdRi4h2Bevfe6rWkAyOiWYqvzi9aWnE2BMQBA9Fl4H68yJiix+"
    b"eUyw9pSYKzE+lAPbJpdlWrVW17wO9MNU5VmQUAWRImTS21FNj3mxMxjYxgTVIxixowkHbeucw6vf3Ki+8AhAX5w7223pHp2f"
    b"1o8Pt4tH/mIOkAOU4IqQeBfVro70an3r9jtbc8qL1K6PHSW4UcpJTpK3Jb4wgT1sxIudX6cg0JH4LHfVjDh3h5txu+/bvdyW"
    b"xCgU4+xpxqCRkWKyuvM37Bq7dZNm3QKxPkWx1l8dVUJFmUqUknRPVvlC6qDK7dS6S10SYshukCp4topSFhlAo+AJ58RInDHZ"
    b"R6jlAWGXYptGSUrmLWMZh9+F76OrmC1+fr+89RlmDltrfW8Vis3ufr2zUu8e1rtdjo11qdR2TglOpxKs1DAuEipm9W+JmoYE"
    b"t4VpT9P2uVE1KC0DSx5dt3WyXC45w+VmlEQoKqJNK4uPultnr0IJ/xk/mRnZGjOs1AlJiiVZoRJYq+qZ4oILFOe65krIkT/2"
    b"QWY0bcLe3SRkKo3HrhFjxtKgPu2t66HZtG/L8WBJr94v43DMp6fNHsGosMCdf+0kJLibyU/P8PIkmRvxUkoPdCgxc6M64VC+"
    b"YwfV60ASi+dfQgeiUskFFzwBhQUuV5/2KRZbb92sQxXWbZJVkYySfkBVleKEh1jhEhvYSKim50/Op1PWMnSAo7dCA1086VoO"
    b"iXWXlnYfwtD7ulSsH45ZezhTSlDYHEed1CxZIlSqxKCL4Q38ofjMPcWLtffAbmb2grDvc9ghi5vFb2lDbyJV003aFxqNReoQ"
    b"fImW6OwDK8iYEkSTOodODNCNfQNcBF0K56rKJRb2kdzFd7Iy+obIEsDdC8puP86rxdRx5l1FCjrzUII7IO3z7yQiw2nbhGCw"
    b"FuMAQ4lRIBXUkAAB0AKfWZ5AeQrhk9QhRRNSYddMQkhaBqlCZTO6Awa4sJiphx6hBOdya3hNP76hl7Pl/XLjU2/05zxCjVTo"
    b"UVOADTwtFeYHvitfCngtFerfCpTjthjt+XbA5L9abzbLVVxJXBKlqKgmbe2pymXMxRY+dBSCHK4dvBDzyKocuJlzl67jjPlX"
    b"i9XkVt3JlFKCTrPbRjsRHMIeiyyKoSbnVBSJSUgZKpTQFhSW3Vkb0Y/4ARk6oO5/WK1DiufLbwRpBqRJWQpEBqPPme5+Kvlx"
    b"dHiguxT24UBF77wkTeE49GjcluIYPT5dBpuHlRLSGCnBeN/Hc2220IGUEny79pM2G/EjcmNTcJBC1W1XlUIaCHPnnQPuE5y5"
    b"a5UCP7f8YA3eU6ZP5BajPrgpAJG84Aa0D4f6jN0J1UFA/cCsAu4qTeua0lySldG7LxWULMnqGZykCgBPKSHgZT6zFLrn5c7g"
    b"PnW+NLQxkrrYxkgd3JVJGjDAJCmiVv78cNrSxd1s8Xm1OyOReUBKoZ0KVmMlFykj1tMhbMi316h81ZD1oGkERtOCtymf3wBf"
    b"pwXh46zzr8tQ1QNXFqkZdY8X1qQaljvko3JsQyU9Ibg0NbJXspMeOkfMCp0jZA3ANrIuAtvoJEMxSUwk7LFxFyVItCz1Pjs7"
    b"D3Vtb9mnh+Xm88ruJHfjfb9CGc4app3IFE0I1gfkWN4xQ/E5MLLcpEtnECUXPrwQVQgPqsSri+ggv55xkmuUHIryxPSDQUqL"
    b"9mekwfh7g0YJSCBv0ZeZTr0eTO9x87973ABuQMFJ1WDEAaQBPtVe3o3zMgRpn1aLx6IcgaNKtD/NVfUvZ14z891EffGb6+0U"
    b"K7ANlBxJbBlWG15QwTPOnqbQmAYIkNCmnyGuW5KoU3+szla5RdmVv7S8gOCIbSBiImHm0q6hD87NsyjxlfTDfUC6rfgV+ZmB"
    b"a3y1fvhC6DNWlPQFJ5SQaA46GxhgLwZA9JctunQIQfLX0C7oc2DMB/svUYJKb4bYN7i4eVpsrn3ZdjSVJQkKJeixPYY1lL84"
    b"EPG4H3nCDwjpsTlGf2zhCpMtXAGN4aVM60o/KsV7LKtDrrTSIFz7BEJwbgfmYqZKsPcx39g75vEPp9r4Sr3rgqwON1aX+to0"
    b"l/vgrxa/6Dx7iewVurqQfVHLRlaU4Eqr2tJaH9bCQJLCFadgdgBs0MGJJ6//APy8uHUPTKhPGhJGrEqVezo7wDegBIPO3Vho"
    b"JtfmPwluJi8qqDdYryu0yas3U7WbDi+ArphdqPMZDnGBk8uz2ZX/f/796glf6pLEoPLAkL75btY/0UQl2G+Vi+++P//zX/92"
    b"8fX78/cXvLBwKdCmPmqu2xPuBOwQJLGMVkhW+2QTX9dDNy9OWAfbLpR3dhW/FbJocevLrX1K/3HNA8ZJLICVpFTRLVZrCvq1"
    b"03S3217tfbsHSp292ixvVv+59u6gjS8X21za33Ih3IXL9F3v1eQ+H352t7xeubdSvK7l7O7ujHwys+R9smIHvTnVlMszdlpZ"
    b"1n5/b0JfvERR6zCI3SHicEHFXW+tRrvoQZVB1XFKVWXO2D0t8P5x4lKjPeiFKtIL73psGr/nHG4HbfCev2L7gDzZAUYm+ns8"
    b"ncqJfOyvAo+MuZ199/f5/HZ984/to11ZKsDgITJp7rgmgbj9iHr2YbncxbCw43pcbPi5wwvVYQxiiSU+T5/yGCN94ydGkvSY"
    b"1pSgMH+Rf8N3kNs+Le5qOYBhqJJEjRJDibScqDVMkCFh/qRMcz/Zw7VHDbjUJQkuj7WD1kstrFD2SV/v+tdcB3TW/r5hnnRV"
    b"wTurSDGgi/LL0jV3Pryy0TEatKIi/4Ce2pYu7xH2lX4jRMyeEiQaIiZniKAd8pFhL5F9oi9S9l5b5Nm5Nm+EgCEUcxxU9Rez"
    b"Vz+aM16u0URuk6AImoP9OKSTHvKmBI1wNHSU6vUUVTiAm/ZRV1fSQQ0iKtHQT2hTB4VB/A0M1T/cL5/ufre3dmGs/rBQgsQk"
    b"rueb2cOkEWExXEoOWgS44uwpn+BEFzBX+//q/Mz5mMtOBV4unI4urfAwI6gpCze0meCFdG4slOCBgfODG9daZ65f1Xi1FvM5"
    b"Tm0mnyM8yh4/1UVADMqHLqKLSGjXz5Lj7PI2evt8SMrk+fsAR0wIif38zRirE72ueb8YwrJXUViWtBm4L3yER5alhJAGVPiI"
    b"ae6VmKl3PsYEj7KnmduEq2FYbxyu2HWfigb9JAfmoaSEEjSm9pkDM9N5WZrKkn0nO8nNX+TI3T1IO+eBX0psk2yGg+YBcijB"
    b"V0vHzgOTydAMKDYuG3L2JqQMbj5voCU54er6FxOCRtwLKmaAjLD7Yb8HaBdyws/t/IjQh/bU5PXJNn2ILTwqMDT7JASJ+Xqj"
    b"EjNQTJSlQhnKHDioYqvdiLW3EWOCSUG0DddvfDBTr3yHTW/Vpb0jQJ4BeeGqUsxVONo9KR+di0X4dGRKMG2igUyNyvCHKryZ"
    b"Jr73nb0vCo+mMlkd5Kv1JnHCxJJ81hKV5AoqQFAmmjVz7vKtrxbbIEbm/63av9Z/upDiC/3/lEQ79ZWIdlhbhbdG7pAvrjMO"
    b"YcpJVMBaNCWNnHKWJc6GXHe7zhQFNTh1xrjX4nG1fVg9Xi6u/oMXJnBxdhf5ywgzGWGG3dpD2MSX7UwTouDSc0lgJtEv4u32"
    b"fUDcWgdN8MH5Qg5gripwlJ3AHNbCh0vNJCNvQBf84i8lCbAAuke7niJiXypnNaDFPxxE54MWvCyNB0SnARn6nOYkMYlvlK/C"
    b"QSVgUmbw7T3uFmS7/PXRK60l1rpG1qKwYY+piIvZe9c7JSgJFSJmcjcHGkIrSm1AqvOMSlDmcqVokXGYQQUHnjg0k2qn9ML8"
    b"ee+kCm1Gl6RIGauHYd5akKabeceO6PSFo5qJ8DET6kc8zEGzoM3EOMEt7pi2BwwtTGta8l2ayhYUPNH2obtxCbHS5Wxcy30x"
    b"4UTLymWHU4JzcMopx2BS1RkIMyBMQr4Xu3J9tk1hgULlf0xQu3gXETAh3rXzG8iiMDmnBCUA5shweHShbnWC7ui4tiCmeLqu"
    b"TjtdwZClBGOSTX54Mm3MUmbXqYZlKuZcLXrPQK5jFhUFO26H9S0PsJmitqHrkiijcFQK0j7NUT32KFMhQYpGECoDYIs5X8o7"
    b"6kmhEgxIkKY4Dh13Jsw2NLtjRyNxJyhMEB/dbSU/So1RiDq29hQGqM1hMRTK3i1MHVt9rpeO5M2U2Kexj+XHi4LfSgkmE0KJ"
    b"PIXLT5vVzXKfNdKbxV8IEs91UG72sqANbz4wExg824RgTT7dsV5ZQOCkLtn+CnxF0jSWLgd6Zv/+1U+r29vl5rWflW0ooHah"
    b"dgf5L3d/aufsZuEAaM7m87899sD/s/+5XD684cbg+wxHBGelYl4p2mBfrbZOq7vaNxKG4pGn9WCWPa4yFlMdm2V0Dh0AdTG4"
    b"tDMBF5GqvpgVrcAaTc56zOTMFFExaA4OlJLJy4jFKFcFRgkKGvnhMH/RDjJkFTIq7neKy2zx8Mc23FwAGFwRZ5+zdmJnknP8"
    b"NsRZVQ/hS+VzTyCzwW4jt0Fn+0SXD1OlhaC9YaQdLo4gG8WC+j52xMeIbdTreFpd+wXXece339m35OGHFtCHCSHpu1Mf1Kkt"
    b"4qVCvmO8SiJlntX+eoWpN0Z+aXghJhi+MUFJKHipSSDb96ewK7F4pMCQfaCIFxVgxwkhqcitOQ/pd/sLJB7Zj01RnMmIq6g4"
    b"vhtYibOmnBsX3qIJOzXi8NsbyF4Qvy3vh2gQrfUYNvHszR0rGbaEN4C6whTKuFWkv3mtena7uPJm8Y9C8qPsm9cTX2lAvCDC"
    b"8qULdmu4oNt+qKv7rbXGXQbY4++3SfCZipUoViY5eHRHRimgAWXHT+zKbhf/XF+vNqGzeTb8d4TsWFkc3rrvF/f/4Ssovl36"
    b"i8N7cbzqeD778/qz/U/QXfe/x/+Fd7TVAPlCjRtAY8OXOosAHaGbpS1zKwhPR4QQc22ZVWcMgFC3srr/5JehJMygsCSlIXOS"
    b"3n+oK/Z16zsnVqBDyMIh0dEWsrO0/DXcLl/uEVR8AypmEELAQXE+8Ze714RIh+eCMO3oAsVih1Kcj67d3L8lkGaxAIWrpH2V"
    b"ZMtvup0/edcsqXV4Db97ZTSbMEGZw/h88ZmCPXEQ+NRbXlqN271OE+DqAhrroT0xEkmEkNiN9Ump9Rnm4M81BWk5beKXZpb6"
    b"/KgYl1VDxFQ1eHnqCSgE26jlhL1Al4gBSkVQxUI0aT8Tfmix17Zwq7Q4f60HeRe8EDnfDNAloZ1GAIJZuavmjweXOmsvFs3K"
    b"7DGmqti3FO5iOX4Xs77GD6wweo3JKk1wLTz3e+jMZZQXGtJdrCVyPhRKcYNVOFjVF50+33EQw8sTinMJQVflcz9xzwg0DwjB"
    b"YIyeexm2vc283PpXKU4LuAR3F5XghkFF+tdBjd2efIWea1mb8cWe8V+hQrye2DI+LXt84EMt5Y+iMM5QnCnAOBIHTe3oqysg"
    b"Z5YSElQdak2cpx1d+Z2SYa9SRWj0djYlCbAxMmXPKGFBAVtieNzLLwr7vsHF8c43U5XMlKFTSe+odhtAuP9ZXa0cAqrdF7eL"
    b"2V+HTKYPEbbx7K/5Yx6MGPolZq7NAdrsyA1KhbVEmO8QUzQfhuqkHCJ5MoUxoU0dcURVtlqrk2PtydvZrlRjnTZsJZ/roNsp"
    b"oZu3rOJVgHeIuIRsFEpQxZ1HGrTuAanikteYm4DNJkTa9Tt5t3zi2Oyd1Ue/ffqHy1X2uulnZ333VTx2pddXfVuIu+X2bt3/"
    b"xq29N7bLx5BPunWx0BCH2L6erftfdFUe68vl9dIFkGJO7IlxNoTGQch5QcPeb853u4i61bOF5ldBwP4RfSut0pkcrKJPvcfg"
    b"reQleNRYSsA2eMdsH4UfrnMfXrA+ZFcwPATmgAgSJ3dYkRMdHiMuDkEMmnpOCbJOL/uDZ8rAqxuAAERhpnbWZ797Bivt/dhk"
    b"tSirzencY4hODPde8RUkeGxckdpRiq/zUq7un5Jng8oMqPeEkDHHiuijPHMfRaUEU1Q3D4ZXdTnE+7sy/4ZIVMuk6j2wRw9R"
    b"xgq0R0oiGnULsKZ1ru7PB7pWcVTLUlzT0iUvLPhcCEFm1Nxn6ycZT6gkzvJ2TgmmSrznB7cjjDnWfhYlKleSvSwWdCYHVXe7"
    b"vHHluf+1mL1ySQ8e+MkH5D493azPoJkq+QJTwRdILOisMynuDk7ycrcjB+ZWWeNWtR8aOiNPUKAIc/fJksSbPQZdwS14YB9r"
    b"CeVGQGjn7fP4zrm94pErKcGl5vIPywGQ4pQt3RFOxauhNwnqEh8BxiSNPRB+VZsKaMddgI+b5d3a5wUwQVfKVBqQ4qBM9biY"
    b"84md5mLmEjZ3ry81rLR3A9Tk9NQkKkCiRJWaDIwVPngcfAz7Ay/DoAyn3LzcqJQHtiIEpUZM5YdDNp9HyaQEqZLNV8ToyaXR"
    b"xxxrD+tICF4/KHmfpuH0xEwbeCRDnmvJx5XNjizltVLuCsVlFIATE1spf7iGdgWxcpoezfFt8aS2zodd8+M46hYVHc6X775K"
    b"U5ufc756rZoQQoFAwcMa9Vpdbtzg4jw1qnTuohzs+27laXKynFrfQO4sfsCPcvbn1cPD7TLOdtnHsJe7VBdOpJUgQKQ73frF"
    b"JlnB0ZahcZJhBU4KXxFpKtax3ZISwqjT3Gtn/3JY2CqRoNCVfrgp45Qor2qDFs5r3oq4e+lX6LQReH0iNlzM3qA80zux1IS7"
    b"5nz2ag+hsvPJnfGyam/LEIJWaUD52cYWfM0KsA2aSVr3X4stFSlTp4sSgioqpyeOKjx2dFQy1bdO0fcVYjEQgij7XgpNFO5D"
    b"1NzwgwvmBSFkwhGIGeS7DwY0leXsZrP4dXGAhC5FleR8+PhY5F35UVHyHefKV5DqRAkmHfKzmFQKSlFBqkndps+2azv/PBGC"
    b"ql7w7Hc4q11uVp9TniHy8hk/RPN9o+WbPS64exwub3/zzW8lje4mTAlBlC0fPZ8WQiY8DVkqIXfNJsWU7M/gAOr/VMyCIwgU"
    b"GQV5z5Tg77dSFCWqMggA2dmc/wxTYt9181pPSjAcak3+NeAW23PflkbkShcU1JgKNW47Hrn5hIDDLETaaa4+AYWCDsbURJb2"
    b"TfX4wdk76WHZB59K3QJddGm7XNl/aJ45r1D0SU6EkPQrpRt1H7KOs6B59hrZm7JbuUcfHXKnHhfWhOZHIPFAyyptT8aZLlHp"
    b"0x5/ZclAaYIIlCmL9uzVadtTVvDkBntJjmrWfW+yv07pYy+zBlv85Gp06RNCzkIdbZb2+hg3uyboJ2ZOCWZ6mv1Py6R7SMwr"
    b"IN4Rgr8apmn2Jb7w0bvW3uVMnHwH3bclOTqRY2+Z+lkmR7miTUpwYI5qLJ1o8B+5ZODPCSgusKxAhkbklKMHEPKECMHhPis+"
    b"T0jn0bd+lCUhCoVor248rxBXOUYIRs+f1+DVCF9DCCId00ge+GaxfdwsF5ernaLvGloAUwNS7BNZP+vE1XBAgjIoqwkZ0ztp"
    b"A5bA2tlNroV2wMLNPSdUeocj7NKeSwebofQeZ27Nzr/CFD0tLVOhktMoTcUOrVeACXya8ycWE+1D6wEP8DpkFKbueA2wJpSQ"
    b"0eX5Op4ANXHOCwg4I4QgTNEk0QNySgB/yCTGaEhYSQQU6wN63QUS8PgWXAENOs1g1MT5T67y4K9vS8GATEqmKgnQdJhtn7gv"
    b"i3Hi3hMZuyGj3T17wzslqSgJst1oC7L3Z2woKj5JSekTxCmhm+uShorBluW/Oztt9oucvXorLv7nt2fspdYrxISgmrlqSsu5"
    b"2CvEfU8BUeKvkb8pOpbnt321r0+42fc0Kkmgt4f04crWTNqQUY6otEtlrylrTXxY37psc/sF20erg1qb5YzdrVKmuq1P1i5m"
    b"gL9b3656sH8agMhX0xlcLwoTERobce/3d4/2DptdeoIg+56iXSRsTTHDXNI2jIswa/3RJmtVk7mxYmqSboMAFE388Tskb/tY"
    b"XvfVoetHb90KRvWoMRWfEIyA6Ggzmj3eQEZLjRXJNQAFarIWTVarXVy6lmPRtbtPsf14cf7e3dHfrZx3YLl9ultd97j3pADu"
    b"zTfrm1UPmy4IHILbfnVSvxq/Eg1/oIeSTtiDNfr5CUE7ax1EHG7QThbYOJcP9SY1k9N57FMQHYJkpogYiTgLzWme/hprcGvI"
    b"WjLsJD5PPhbKE3Uxux6Hu6Bn3h72vTu+DzdOSaxHfA1K0FiF+Kx7qcEz2/aN27lRVzrKIt+93rPbHr4qJExm0tOo1BbnOhPW"
    b"acYTsyvNDyyMgxAkxqnY3bs4dPe2eM20ab5Ow5h135M6iIAx4jaJqUqjcz4zQnAuJP1i+6R1cE+CIJhYQl29mMAOZ7QLPRnZ"
    b"5VPzc/KKRMUZ3wwtNQTFXNFzIHSFK6fcDO9V31XBJVQsQh84b8WoM3aQfaocISiAYXnRS69HgCWEJE7VcF66ereKbuwrq5na"
    b"B9vu6h6t5euvPpyxykhoEJ0ILtw70a3zabh1SiOjF1uoJ5fVi5x/l4VIhxNglwvSpvbtBqZ0TCa46/kNMym8QgFzqATtvJ5a"
    b"lMaxl3G+D1QlBnONfoEayt6p46HJNB8faut99/FzfhDaY1kSgssVmrap3/FbSnuPFyGYVEU5ZW6M9wsTgu/hO+FdHO6Cb9dB"
    b"+8hVLlFZBmWNbdmDh6NQhC5NmNC5ekV7vfamlOFF+SaTlGC87SGf6WSEBrOEEPplyXTbxniON6vNvo8Uc3k0eOi8NkHLcnAl"
    b"sr1GfynNUIsDaNNCnOawPs2Um9bAXrvHdIT7UCi83knilYI+dlgXY4cvIkVhXJc1lLGInRMiYNGdz8FeUt3Yhi0kNJ6XpFHb"
    b"32FfSkgRbcYCTonTYUyJkxJnUr7ATEqPjUEIzpRsS0KmAV7GTBUORbkNrzQvJYu6i76sBpNOCUEU/TM05XSxpc7evgUpcXE1"
    b"GIRuoOWG6krjuer9dAlKfsKHEpLWHU3JI84l+jcYuSYE41FDxmXEL2XU0aCH+XPnaRuOli7Il7hUMoVJaJhWAP78XDmwt9cz"
    b"jAv9Se89nkQJIZIkilYYQOSPFMDXcUKUt4wIQVQ0fticGhRtEJKvIWnIDQAK4nR+u/RdDH1ej7X7luVADrfA3Fk0OMumB454"
    b"oRmog3OCON/kASrrB5YvnHKva5iCo2XUBmLb2VMxiVxdseOZ0jlLHNo5K5XeoNuryrtnTkpybYgPiJ4iqxKJgnVfbiXz6tve"
    b"v+AmoOBeaADFLiKESjwheTdR6sNI3Qn8teGBeKk8h5LzkvLovdH1UJ4F5z6EaQqgjQ0WzDbQ4EabnM1qN7P/2AXxy7hmj/2P"
    b"yFogawGt5V92k3RecW/ALVZwAY18wVer683vT7dfhEbXgva/Dvcg/zUClSBR5TzDYx1RLpPaSsoxORWYwDHBVPTFJwER2Wkt"
    b"m1nfrc23d1jcLH5b3ReuJOeOqueUYM9Je9ysl8Q45G9CUB3Uub/8YBWuqi8ras2JzjhOnIEzFVwbBediDJjXq6A/8teBS/yl"
    b"RybgTNUliyMq4nBg7pzFkTAlBFUlBnu5TUUOprgsQreA4t+MZzDz7OH9adKWgc2klovvOE1DBHQoQjAytcvyaPBR/4uo3QY/"
    b"oIww3/b7MC/TeuYTeV1186M9SsNBKh/lxvs6GvBA0WTt44zpFlMSCEGZ4pIdIUSgEJ85oHgTcQd90Td07LOXXAjgkw9mf4i7"
    b"IkS6AhGhE5mIyN0cUH7MjS2Yhi0YbFPMX7spQmP2kHR23aNY8oIUFaRC92x+En/I9q7cTSU9YYSvuzkJITgO1QRH8dDoyBpG"
    b"LgR3SyDvnPf4jhlgENNC7mxn8ivG2hCz2ISY5W2IM6hbyG+h4P9vAXG/gQ9iYenjwqRKhPzJt/z61l5BaMnlYxXDQsg1A0N8"
    b"tbJDvw5vTah+eTXeWuGs9FESp8ClZLcHqhOoTYzqEi2atC1WMMpqSvqLT1iwf81Eu53kv7SIO9hC6WszySRXjG+0xRyIFgov"
    b"0TT/V/tU3bqP7fN7L+6XmxsXI0TAwQJnq/44dMbGlFYplFEvd+z5rzaUt9fPW/hqAtgZ6/8OvNaaBSz/PgDZQscOPjMkxuu0"
    b"+tVqE7KgXYuSVX/T6Srkphj+RQqRPDplAsHNmz0M5OLe3nS3q6AurveC3Ilmr7OwCDGh9mg8ilVUXsAlQqQ7I6AFXbBlNZnj"
    b"nsMevaQtgkgfkDcytNNFMZpelj7aVVDMPo1GU97xg/J+HEowYppmPllJ6qNQLdaxVRMCDkOXurbEX7bAX7XPPQgBukMO/a85"
    b"CBqvJYEfsuih9VlZIZ4Y+KFMNUpJApsjzQLRBOvQn9+hXlcdq5fesXIUytG8/jtBm1K8LIWyMqVnzXjT7qF/5CJVFDusqSKE"
    b"pOd5w+Iipxnnaeipw8hAB9iEqrRe+6z92eXT1g3x1xJ7jex1N++eNe5AuRsirvZNPYorNSiQ9u3p9cfLtavX8pNneGk17ov6"
    b"qKjApD3omwdRgtVUOS/fqbKkQVkiyQCfmpBN9NEOYxYdgJOwsRyneg3tAWKDz2tDAcY1wlCPrb8OAUu6EuJiU27Flbd0OlTg"
    b"KaFBRXs/LgIhvt70Qb2/fEz1uw6zSTvot6fasd2wmH1Lay1RB7O74vsvvkZhGoWJKlEmaX+0oVF8HJHAbPII2yXO32dGLcIT"
    b"Twj2LZP1mLV2QI5JRzzazZwSPAjKcfm0vBwJ58BVLnYl//1RqcgdSVCUc0qQ1bx9QXn0POx694xlSO57QPoEyaSIvkO/b4dA"
    b"iWYk1cS7iq5X262D6yeOtoRVB7AVsqi3Ds7x0VpMfzA0P3kNKAPBAlFVyee8SCEtHAzfqzBcq4TczuQX8qwkVKFQbUYc3Qc2"
    b"WemwiJAQTFPUe/VUmMuOQPx1c0oIeTwFKdPsA8KTbhYp+m6Co0LcVTWktCzyuagdKYMk+kAwFqZYiFeHKHBS4uLIsSo7GY0o"
    b"qcLkBxQwJDpomJz4E1KMwoOba1EZDQh1eSrFjZ7HKTwGvERWAA4hk2ar1bQ8qML2lKQxpCvtx2ab9XO8aLKCbBlKOD1bhnUK"
    b"7aJeZ/wHtS5ITAm+Oo8f+BFPnqS9BMlEh2qNepKv9dU7fiQB1QAI9Vw98wq6J1vMKUGLUv7WqRPmUUrouNwboFp1cC0IJ6LH"
    b"PiRerqLrbuqYBheeRBhdKaHmWgjD2r5sKXfMxWdmUoLxaBpqTAcOJc8h0YFGJ2DOCGirK59SJBsW56xl8/iYZafwqGZOCdoV"
    b"jCmG/VHbTEEDLUpIADHbIfFpcIxHoad3og5Jc7sEfI/t4b8DIYbGRKNLvmWCxG9zBagpL4JiWrUOv4hjfnB1GJUGu8KrhwaG"
    b"Mr3/gkwQShXkquVXaHo5FZVgZCyhb13bwlzlMyzQjbLLuHgr2E0XcsCAAP6Almmp1O+uJemsdMfKMWQThI62osoPbG/YcZEJ"
    b"bjgShyPdXmtLw+FBbPnRhMZThKCK58XKia26pbfqeO4auRtMqXq2A+PyxejKhLCgeeaV8RkGlKDHboGMn5pLNi8Jhtn0HgVd"
    b"8RfCW/vTddxTyu/49VNJBr10hM+yLy7YsO3s+G7tfntEmA0qQuPO1s4TI7oTb4Y3+ab3VBAMzqR4t+1huNDWFDxEnEgv2ZcY"
    b"aI2nunZT3LH6xNVpD35OnkwVmAMyAmdvZj/nD3nt/QkJ4Kngx3aAbq6IR4iecm9dKcMPaSQGSXm5XsWEoERJ4Tt1gRrQXFy+"
    b"Y12ctZMFOj+JArtAN1Tg3+5Xt+v/5VrSkeJBD7N79/vPTw5z7MaeiHufbHS3+K/F69m1y4e3s7zeV0Sx749EnUBWaUNxvM56"
    b"ONxdJdwZ9VlKhIilBDXGnWm/8KrcS67/kPy7F/rxUYLzt0j+Owha0ZCKAkHNBJOMynD4ZoTgsD5ebAuHYtSYIF2mlWr/CTtK"
    b"g2UGhHbesqM+ItIqKR6unAOhpSV17ZFhfqkhJZESRKqnTXwYHcROfZAsmb6KB8iSJVkGZRkok8nZobERyjNvcCCtz2qs1NEG"
    b"moZsPErIrMj+07PgSmDIarSVKCHV8k48uxpDmRqMQc5mkpEbfXW380i6gOLjyirIj4uSIEUF+VQiPW7+RyCX/zI751ttU0i3"
    b"mdfFslPsBVOCB9PlpvjRlQsOBVGKH6OPfsQEb8MpfvWGSidi7/ASJG4P43puibZ+LrvtzWw4VG9mQ3dA+hkq/QyPRwDbhlz5"
    b"jzss2D9ulyG9Mlz67DHurUYEhG34vfnlyN78/msqIOQVEQLCNeFcDo6JjwykbTItUmPPNF2ap2/sxy9/W8we//vKRanm81tK"
    b"oBIanCPfzc6UX73DfLrk8509reNebE5TVf/Ul94KlRV8hSo6Zff74ibyzr5nBikFXIlBaWt4nU3lvHB2NNuH68vF1X8cIEeO"
    b"KamjQeZMkPvn7DsWAEuAAO372nLv6BzgN6yaATgMSggA1dxwTTWm8VNmBrir6vTJjCTH02igPogSFOYPwpG4+NVv8F0KxHa2"
    b"uFtst3Zut3E/VhSjqRjVu4UVN75CeJRbIp9CSglG0GTFdmKLh5hLUCMJQWFLV04b+9cPFxl1zEC/YkrQGadvHhv/Ip4YrDGO"
    b"mYYmWoZ45c3xDkxupjrYTD3qXcGF/XN4j+7Wrsae//4uZKxBPFaUdPt3kW4VXJTXLn33arH61bkpmSGICjZq6F9k9CQf7Ccr"
    b"eygtCe2RVveflptVohQZ1EYIQXowpFN0Igp8mt98vcPZjDic41m92BW1+EnVldVTTTVzxT/2g363z+G9L69JynCpEEXHG0yS"
    b"pqRVLC5X28fNk0usydw6y/ytEzx4lGBqKIxOg1FT8Llipg1uzmbsIRSvtXw9eISSJ495JQJjStDpK3H6eFxmMlkfNeJhixtX"
    b"LWab5c0qCLPXyGXQjPhFanH7++QOY6Y5maIsecWf6qD4mVjl8k1yeZ/r1199mHnL6ZrXCSS+2s5xpxKfDfnyn2lkMG68nMQG"
    b"DVTHSISEr4ueuD08VoFvcLYZAsRWJRpxKdVnG5equ0yfpR0IW9l6v8/6OSt9FF0tKXOr9SzzKn2ijyFpbGpuOnb8Vkm8XT0+"
    b"Xfvc6F+0q1r1Upfbh+VVjwQfKVuxPWolU7B9O/N1kqvBWgFvPYDJTwHOxMohvVXufv91dTeYp0+3duwP4X6EwdcAWyZraGZV"
    b"V6zCRLAKhhzsfQjpt/X9qwtRiTNepvSNmRCUv5mgB3q8/dv17q0b6rczSmGNmichGAQoaye2Dwe+dPJUn1XP8f12+WmzuunB"
    b"tPfumHgRo1VblwSbCgWbVPAzTmFQUAghdCHhJNaRzRpwd1wXJ2c3W0n7knN4gQh/mQjEZMqWKwOKMfuqkgxFZegUr6BkLZA3"
    b"mvA1yFemfEcM0z0SYOL+QcaUoDM2VRjBpJoizU+X9oFFSqjn5qBRlRL9yqJCDHN89WPMpaokQScz52It3NJfOGNoaQ2H4Ojk"
    b"Gde4qRpXLtd0xznu48orib0pqBTBp6Mol60Rv8VuzfepuWL2J3IH7SFoFrPfb54Kj0fw3NXY+Zv35MZVTMWE5xowDyQ2ZjCS"
    b"HWmQ8BG0jktdEqFwHKYqZhKJY8ahUYhlqliz+N30/KEaCtcowWGp6dJQPk1ystQY4anBYtZVScjHxWbpxuBegDJvaYC3qdKc"
    b"sWGezgt1YcwFLQQOQIyk84kckklUqciNRsAt45LWunndsaPZOeftBfrfpbMnBGynEGpop+X/DCBTW3oVXIrZpeSF+ugFJahi"
    b"Etwxi6NxZAGCvnlWIQa3WdMj+TzH9HFCa9x2dY8kKEcfnetdgE0cxv4ZnRCUcQOSHOJvzUriUlOKBTfv+wTQ2HNVo2enLjaj"
    b"brPVBtRHtwkHjRtr483jGrKPkrEyFtKA5pbLkqjRBVJDU0HZHSZmsR22/3Z27gwxO63vZheqEiXZEmVrxETn3C/r2SILXzrk"
    b"+aiSYCVQsEqt/GHQS3cE7uFMFPkb5O9a6445y6DBAM+e6vm9S+mZ5q24YFT76+OJZjx8yFZRv+Wldbg1u9LWnIhnyAuD49a5"
    b"siV9bAYmI0aiCtP3BVD8XbxwDpdHKufA3Kuk6wDB7q+wJjhTUXA90b1VlqSwo+NzrZ5EN0Hfo6AwLDGxDhiYSpCS9IA9TsnF"
    b"3geUMDYU+ppyIV9kCYS25Dw+tEY74U0JHqzoWWdN+rgVITjsU8alcsxua8BvCISmUHqW2PAfmXUJ/rUG0ILMNK8oVUFdI9H+"
    b"sfq8uLUXxf3aecFunaN0Mdu5Sj8wIwz5Qw0iX1bH5mhyG9EXYsgG49u1ZAV9mUugyKW9k44FMBqP9aNfZnMY3Bx1f++pXLzH"
    b"B3w+/+7QKuyZWiSvfoP1hg3mahbi0JnONZlOWClLhJEXalJ9Xq5dPGVOL4Ie4byWBxo/09ahwbPU9i14C0VgPfjGDmrGiVre"
    b"xnhBZd3Jp1IKvr1pMnaJ0Ota8xMdkjqv9/P8ZnDbMfdJKiSgjxes9f3FuyEhg1i/Z6e8T1RtwD+DKRhTWn+yO7RP4yQE6XG6"
    b"j81PbrC2iYClV2m2TdHTXC4pR9aUoJt0ew4rE8cA3s4eF78O8J6flpud+je7+z2GRuJWKkTzGzADlXkGfakhMWoyxh5oURz2"
    b"8l8WJdAd5wBhMplxJyVxNqQohWgZroK+wZbu1HCMXuRN340wr6QTrpqsTlBvx3MtSuYjIhfLFm59dXwNdgtAVzFBuj2gG3Zb"
    b"f0yxOYhrK8kR7tCY6rC3W8WrKTxOQoepFYgyhFHOOGNjX+43472zHeaPUuwf7yznVYRMHR7HXeKsZDpyAfeLrz7E4VGZTz+p"
    b"xBshYy0HCIbG5Loj9cOYq9+qMcFfXDRZvjtgq1JWmvAO9Z2GepU7mmyUpH99YFL+Y0HezUUJCZBzxzwrgO9Hz0LMs3N7NB5N"
    b"ldZRd3l9op+oN73j0/lgqUpB2VZUjo9p4Iowd/o7qzhtFjfLuzRllMpIxmKw9Tu36vEY8gvvkgDpwqveOze2HnGw9zwXjuEG"
    b"pFGiTgN97KQVM23p/qVnsm86Qp6N7igQYMrUKCIlRICbkpRkLDz75FS2fW7Ls7CXEs6ie2uxzQvLfp/L+EvNS1AwAOl3lz5R"
    b"gBxOejiBhJA4iDq+/ne9+bwB1xAwk8DdtU0yJe6H+YZi5t6TQgkG80i6tN9vH6rcIZtgvkXM0MMTUILKSDjIZT179fHi/P1Z"
    b"SahCoQnCdHdMZ8qYp4+yUYIx0278cEkyBmRRhu/9nNz2B8KmQsMGGEOVCpSFm9KqkA4MM3R5Q9jDhBMlqPQSzlVgLaw+tLxb"
    b"27f9pbgv7tarQ5j7AFN7vBpEeEuccZdv3RyknXwf0Ic9vHECQgfSkmkyiS50zPqGnAdKCNmWhwwkWO/7bix9wrDL43GfBPpw"
    b"JEvCpSzUzhThTsri/vfb1XYZbPZQ2efRqK/Wm03fUnrm1tOqk7dxZrtTAv4Sf8ib/MI6YJZ6TgluR2r2i9h8hkv2guh1Dhm/"
    b"35UBR0LHo7y9cq14dsDcQ5b+biZcvujGeS+jU7gCT/c7l84dJ/jTr9EGPs8gigT5vI+rm/0crO63T59WV6vlfdCQdlBG2U+m"
    b"cls4sCGqLngt4LkSFahMJeEjNPQ16ca8WY/gluP2fwfnWnRpeQiZ6Ots2UbqT4p4ygqE9NgkRc1nLNpdkmbI9LmqUwnZCd2A"
    b"VuB/sNdGyKDOL4nEO6o31osjOE8LTn4UfUNYe4B+cLuv3zf27ngI5cLOd302ODjeMJemU38b8kEhlVzRDxpBBMpLUURltVII"
    b"wV0RLbs79k8jZMQTE7sswKr1Wvz/eQ2Rr3FvLP28dNlPOYoRb4HCRI/gw/pmJvpEyRtA+aNA420qxe2h/XPL2c4q1gid7axA"
    b"zZXH6z4qVj4q+uVN2mK3g57gUcB1d4vEDwU/EP8ygjA1b9nn+Bh8Espe4eC0STTS/f21B5nY2k2deP8odhmIaVGMmht2WIV2"
    b"7TGX1mGuU4J9Pk9m28GKBxSXprDi/fX75/UMynorXRKj6Nf71tKnfn3ISY4Joi/weA4nH2GrapCjdWGrvjttq/aqOyEYDLxN"
    b"cfihYUk5UhHSZ/fKFxuTb5tHCYiV003vJS54QTVu6brv+cTqmmFT9Ad+sU2g73egQYB+DzJqEOqSeqoxBfdqcYiC+/b/SoDv"
    b"qUxNp9jfcHVWQxPV2/nXLsb0OdxnUYz+lauktI/RXx7sL52xEx3CTZSQmehB3JC6b82GCBLVSwMxGv17On5OqyoZ1Ygdu/W5"
    b"PnYH3a5vVuFev7Ir4fSbV7Nvl1d27y4ItNYZ/0HSX8WEYLTDn1KHxC9Ae7n46juUoiqUgrWFXRw5RAS1h/vl093vj6urddAs"
    b"ouoyu8LUwC+M1hvuMUH77KHTRlsQZlBYxepqmTI6O/K7y74cIBruhN6+9EM0zr7ulQV1gobKC0um2GCNZTdW0Re7Sb3f6cZe"
    b"mY9/bBI/mo7dsHC0TK/vTRA8mGFRd9VghfECvT5JCTL1Sb1op9NYeovjb1OYwqz2cz2WNu7rHj/Y5+sx35coFtrBpPRQLdXp"
    b"nmsqxIAQIeamLoXchmDYvpTz7RcVnw7GZ3rRL9E43CqddNIneJ9O4O2jf0vtIx07GumaBijqA0PkHHOdMncPX80z32/g93G5"
    b"93WiPSPGNBViUCridY/cwIcc0oBkAgQzL0S85HyzvntY7c/Cp5ULSP3x4Cra0071EWeX6NHGokJSvECH5EGvi73u3+2wPfdl"
    b"9cu78OTxl0EQnSgeapKe8a7H9whAksurx7VHMJ1lm1pXBpUbMz14WagR2+ulyI4SpHne8CUypwRVzXmn56iOzw1K4aA0NtKa"
    b"8IoMb8hrLNyImftuZ5QgPRi5mhDBzqIHHCDJaZX1QUoH5FvysmBj7CAD1UFzOIsf4olqliH6nphTglFJYHg6QsOGtuScz79f"
    b"UYG+cpYSpDlU1TpMoESBCtryjMqzF/Y+o9XO/GZlrzV+ZYM2SQihzdw/dWV9nzBK0PW8OdK9wMpxykM9pwRRpwHU0wVJmFYX"
    b"0Wzm9TONqI6taHcyCUEVc0BK/gtIbKFcNYhxWmfNi4lCcvl+s1SAN9NjguwVsbGtz7Qjm73atd3aNauLVZrHzeLS/jX3Tl3u"
    b"v/mMn2WZfl3G9DkN5F1VMcCTdvVXMcHIkryLKJTiY+Au6nq3+PWL2Xv3QDoNgwcpigUpp6JSgqmhFIy7gsJMb0P+631oiLKf"
    b"9vVsbefi0+36F164NygpoZBuNOEygvRnVQHoPCUIf/GVIwpTziflKlGMSZ3O+Q65me5j0KQZJBkiyee9mKNDPZS3MjgKDQ16"
    b"OpoVnSmf8o6G89JcGRyBwuba3Um9oSjzZL6kSzV83vVvwnIXC6k6rrdBiJRId4j8MlXKdyTL1aVVha3e4h5MW6/vPK/G6RGP"
    b"C5I+c7u++cfWeQaTEEHMs8Pz1DmEPn2Qx54dQsgQogRldRTxIltD9FDK0LWsoCYwe2MZ9kb8qCraQpTsQJdbrUYytdm+F8Me"
    b"oYF+yp8eMNEjdpXcOl9OSD+nLK0qRwlJy9cuU37DQOczT4XA69slUut5o4vZLEO6ttV5rIy9e+VyffXT8vFxfX9PCk9I2Bak"
    b"6zkluHibOtqmPBJ8U5Guqq75TQWwHOXc7+D+drkZayvSJ8HsV9mnE83sb35eb1mp0jv8KcGkLoMTrNCGJDNYLYwQ8FiaaspF"
    b"Zid6+/TgvJRnadizJNA7uxoQeACAOOUlKPOAQ4LDIUmv559X4fxzaUMNuquRfw3s4wzGlDnlGLzChOBqfvIMR9ti+IufGsTe"
    b"Nb78r0V8g72Zff/F1+Q7Ag51TPCAioZblrpvpTJ43+3Ke3v8J6+wgNrfoAOXEFw1QkcFxc7n97v8rq/Sdm8xI49kRQmYyevm"
    b"kl5fl3a29qHQ6FX+pv9xQWXUsMEyLfjg67Mt+JjTGLC3KEFCMYhlnz/53zoLLZQiODthBzbqk/DuLu0tnQmBNZiYSghWHe2o"
    b"ZHrTBRgWCCf/YvczK6SF3d7jElUvNb4WI22UQCEy6MmdaG0S455wd6mulNCQcsRnFRdu1RZyrepJt2o2J63FDHnKm3bW2b8Q"
    b"KnqAblab8CgvfXLBz3nmLX542xemiNJEHZobWBAYgl9d/gpPSnQlucfb+No2Cduaqmhwfw5F0rurs782rOVRV+xGFr4YOCKE"
    b"6uC64h8hpgSGIqS9nr21CtOXvFwBB0iIPtlE5M6udC4PM18/9IAN60+fbn13dgfcS7loZIvNi6PRuLTmhQ9ShExYO6LLfS3i"
    b"x+9FVVk95GPsrzjj9nWwSCjBAHADnJn9RGZAS2JGGqdKJ1mcsBm+TDbDyC7QOG3ae7Mkp+goV03xSHHS0bUjWXHSZy/HhNBi"
    b"WjbwPhyy6dBtUXUkKmflEYKz4SY9FNOyP5A3JbhkaDldmM8hcy0+H13aj6sOom66h6ftw+JqyX9CCAYRgqkoINCk6eVx7GLm"
    b"oeaUEBAs+1Bp5yRU2JEAE51c5fSKmhUFiafkwevi59Tuv5jgX0DFP7BRo6a4iOnBa5ZJygpkzndgH8WEJumJc6D90mGxIWEu"
    b"PMDgROV49iHjDqT8JAoAtxW8tmWUhI/M6gRlsiOveuXamDzXOIIh1sGzrrhXXA3ZUujOdu6/t3r26nLtwf9Djsj1mgQu3jDL"
    b"1fqCtg7MQV3YC7vsJZqaZPiBdjjQLvfqUqPGe7v5xQkmZwe6iwKWH9Yb572ZM2d/Pftu5dP9tk93q+u+18dm5sqQ2cH0b31H"
    b"zBsrWfOqy8elPbLr7dXqts8UXURJbw/2QO+iwPtyLbsz3cSeEXuX+6CgNhOCs0S7Q181eu1mL8KsLPDqMLJoLVqeewOLGiBZ"
    b"O557HNEKJ9oFtO5JBREvTLYgTHok+lNe56yoPoZJCLKaaDEeKEqiKF/6b15GFD0IzuWn5rXirW053/Wq8gbP6tcF101cup+S"
    b"OgAcFhVepT6MsSShXIZQh6ATHeRBycJ+PBgHS1REY3NNoUHF6ZoTDvIF1Z9i5sK9yjEhgLuSDI8T1TUYSwODc1em4p0J06GA"
    b"6Sh0DcOyT3b3nD6LmHuP+U6UBHchFt42ma89hTbOVIiiQhofZjhIXUt1NspQoASV6mw58B7J5Fnwowkt7gjBPLu3JObf4eC6"
    b"0KKTd3jv12dofHe/eni4XXIKVcQ94DVSgimKo/oBEREH7GKWAmWInIxsBrHVdhZ80/JMDnEsJvRtIwRMdT95bAFYjcpIXHXP"
    b"tz0ce5SXcblH0SMSu0igO2NOCpdJ5QJTBRPCZ0a8LQkwVIBOShfpZH01dJu72fjIytI1uH5cEghFbvl1mJkS4hacpAzMerRO"
    b"I+KMM7tjgle1O/lcmm3MuvbJvxUpQ7M7u6BGD6lVV65N6up29nnx2yr0Tb1ZralaQUXBojVZ3YUJUR8GvUDFCJTrsslkSe7n"
    b"/UMyFBcyTaiBM4oy1aGur/49SQuRXHYsXSq6LfskRF5Pw1vpY26dnJZONaQq9FiuSxru+cSFsg9+jH7CHAEpcGiir9M/bWgS"
    b"toL0d6yQJ6vPQuB0EYJonl+IRCE6Xfv4iv3M5srA0REAoBYTVN9ue4oH8Euer/GFa5TQzs0xjkXKxdBJqV1Z9rPGCYUAwAdB"
    b"YDNd2bKpj43cUebOaU4RRu0W0uyb832PKkZgRJxPbHWzfvrTFg+bAMciJaiqFHy398OXiRXrzrYsCpGZ8VTj/jas/vLamqp4"
    b"US2si+j9Drx6cMH6o7yfb59ulG+SGzmrhpaHzMcFrTj9ODM6D/d4l7ITEHx1MUEmRYLR5fB1FNHcZ1EKMSSEzPhlDfCnlKAz"
    b"iRsH1Evwsnz5CSXo8tSlb2oGaiPmaP6Hnz+ii2magsiuzg5Asrw7+3ZpYiQNZad3T6mCAu50jsJhqHilYHVvN7NHzup78qhZ"
    b"8KevrRI0PD+vZ7xI+hSJOgHSOtz3xglrcfY69yIZc3quS1GKb0CpdEnKz6wUfiwKpRgPliiPjehkUuBGBOqWNs95XoEd3MQB"
    b"9aKuxiyZIZl7tycnbMSQTEEJmQylQrfl0Gh5bFQSdS8XYS8qpzE25+eFPWDpFFIJwjVvFwL8vqJqSkM5j9CXFxR9mZsxAfs8"
    b"6N2Mp3dK4m6IyLFbXqJCGXoevNiOd+7xbk4JruUbs1STmsTsKl7zsiV6mgnBar16kpILTT8pF/e4U9hjfwOq07cGgilTAiKo"
    b"cD6cAcuvwN2noBDDoiql2E3bB1SIXWsNQpx+Llkpey/Revb599vPT7de2QoOo9RbxI3NZytSgoAS0tPNkLI8mckIGTZEqcEM"
    b"N6gat4PvKFo3R5s6Eu0oRBGWpcTvPiPEp+gX2ihQOeFVlyRAb5LMhpyu2rdL9vPVgyNYwZ+X17uAep+BkCQoFD+GnoBQnjBB"
    b"03ToF5ugcu5UzTtWCKxam6D2Haad8zUZ13FNBjPo0O+ZEkySMZ8f89d/fn/x99n789mHi+/Os/56AqDsquQIwb07p8daOIHB"
    b"DJIAMtKO5nVile7CAwUvN6vNbHG/vL31ey7TkE5ItB8ojLKm8MBwU6PW7aFhlhnoTCHRlUkJ3bw7Nigs4ghF5vZ2WpacU4LV"
    b"weWBXvCsC3wGOiTB1KUnRoqRTI/JzjsCi1vRoSlXd3ZS6sr71xfsi9TjwkiIecuCxvr1Vx/ybXsEQaxz75oiTtpq3vFBZ7Zh"
    b"EuXqPpYQjEcJKjxnAwSs1eKDZpAJxipUfAlBQtOkqUJYd3aLsdEWzqyiJToCVhyqtUJ6FlRnCQPtFWJC580SwQt5t757ul9d"
    b"hcZoT1s3kl9huQ30DaD87QUgak35H6AD1KQ3k72x6/ilcrOj5UHMSRcr4uZ3DpAqPhEmeEVUzD1XsM1WYpK11pAHKigsWj3v"
    b"aliFE0pzozVwDisdL0oIqnUkViMY58tf+94nkVazh3yKsZgW94vbP258adVughfJoBUOutLz7jm2RvDyxQTvQetgW4/4l0JF"
    b"S4ipwdrVkGBCd6H9dyufce06aB8kaOJV5ZSGCWt3HqHL9ct0Xc6aFxod/BpagNRmdErteFPN5dv0qm0xVt7GW9ZgeZPAaOLD"
    b"H1ajD25uV3vr0/Ltfxe363/f1WQy8gLChCAlTwKTvEtb8ZuLv9P4bukKbF0hmpFHb3OSd+1QimnedVfkPZzfS0u7DtgH6wes"
    b"bhlZeKt5GEGFDKizKWrTera9Wl8v7X2BkN5x1r0gsKSSytTOKaM7evdGz9LD6t7ewutPn0JbZtRAWoL5ZeaU4Eov4FonvpA3"
    b"Wr7R6o3dyBEiz3oWUEZe7dcGYvxkf1V0f/lcYA1nhzwlpSpYQaAC6eo4P7Saa0UvhNRcy1pjxGXF+qtqEurAezY0/ZPp3lB9"
    b"I517a7D04EGL9MZp8VXEIkddvAXe2w3nspwXe3SmCJzJoYLO7v8zAD18XrhUlKvV+h7TrexXNNApIiYIdzeoLq8GZNAzfTHw"
    b"q3048GnXGoNb0RAK0djRpsqvaHbvk3yxFtqCJRuTIBPhPhzp+5lsarhFDWRYka34NusVKMIPRRdpyBWnhIANOuEt/DL24cfa"
    b"PxlcRwwXPacEt80nCZtUoRarEN4bRwkaHamHXH81BkTrYkD05EUie8DlNrTweiTyaMOZe/vz7cqvT+RUfXja3Cz6TBR7h9yu"
    b"XIOst/8mWOF9clNLbDiMVYzukBRx8Gu8BKkdErQV6nUQ+QzTd6UYs8GkGgLb6NA3xTNsCIlXuEoD/2IMMBFPEZqcDfoXG7Da"
    b"JH+ru/bG8YZYPDEbIiSujOyJ/j4nhJAmpk44yMyV2Ge1tpCFioPN1hzv892//csPgPPMXO/SQ96JFkpcaKxWTMf2XZXuKBFC"
    b"CIQgoGXGUbu+xpA6IciGdnpN7o4h+/Prdz9AJnOLmfXJPVW/jNVW+UoLWuYknTR2ILsoc0Dg8bbMddp9kGrIicqMXZfG77ps"
    b"3oi/7zQmbxBCkkeIc/dx/XSVYkbZJZrtMmRLl5+kl5/MjSy6/EJkxcFBD03eeB9VDe4Q55joIOAhmPydPqbAs4Zru+lzIcUh"
    b"umMO8y9234TsIIMLZF7QBDCIDGCggRtK/9hXxDf2El3f3oQdlhTMv8mhCVFlpULtRVbJhB6o8vHXj8brx5jiPhfpi7jIZA3V"
    b"4P4WNbgdUQarkX+1dKUP/R9XsmRLqYwFKopq2ICi+anv0TK7vYUrtYP6FkpQZuI52j92fTnvTBh7sQpoQi2TmoMks52/FL7c"
    b"ITdMCpZRzpp6gkXSI+UkR7BJOuWRzI0OYgzH6Xn9XZQ4LnXOjTOldqcGiBpKcBqxYllPRseMmTZ49kO6s5pugV3dXvsXjvqn"
    b"GcNfiKDPYCWZ4vdzmjr6i6tVvGMdaxV9sRvX31NIPvZyTMSZNgKRc0pwPs5nFkgQu6nv0xJkUxJIu2Lm02Yass/UnBJ8TD23"
    b"8TJAmemmxnAbJSis+4hcW0OpxNAGir1SRCirJATdJMxHkpn4l0ulNp0BYOajjPzC6QztmgjBKdSivBT2CV5ePYX2LD8Icc77"
    b"X4QP7ROCA3oVLx/4qPCYph1DMqfmwNwsorcLVOQlAKWPW3F9LuzXPyh4sDVm1miE4qpe6v7pwzoabcgXExhwFyjBFJfuqAQU"
    b"DdE4SigLTN/vKP3DYBDGJKXhecXXobEVXViMwRJyq4RJqphLOQcjWhWvj1ClIYCvi4J3P85J3eV6u9vQHuqfhvaGy7217DOz"
    b"uSuydohjECFu2ZU60g9KbAd3XVHrQpV2xvrSrtnTfw1AMJwJIT0jQjAp57GeclYp6w1/b24645nJUSHgta4WgBBMm6xhHhDJ"
    b"i+nL6OuSuw6CQKLfkYoPAu3feX+m+mH5jnBc6EJ7vYQQVHPonZuk5V0+OUttF/m532US3LEZP9QntWtL9wxqdDm2XnFS4oe6"
    b"z2eNMz+uPrsTxgxHBnACQpBm4r6c5o3s0I5GdJ/keJFtMizcvtme5iWEIjVCMFOHQ6uyw663HzzbLlZPAU15u/I+KkZf3GU3"
    b"F8styW21PwLOW7C6TsEfLyWvnUqQFqAzC6/ADd89WmgoZqAEq1LzQf0TFSnpcQo0RFF4caWKYUM8D2JOCaqiSa0Hb+vJRnsd"
    b"EmhfwN0lfVPdmKBcRdGx4/rHyHGtKnSId9NkDTGY9SZ9nGjX4AqWv3LYhy+z2xzgRzunBF1TqMXntK1dHKuZU4K9oPjhTVdt"
    b"71hPL9VBpU+ZbxmD+EsGGJrrWCqwaQAQWpzL2G3e/7wY61sqKUILveV0Rgh3yY07WwRuP5EAkItCKVfWvgiF30Bo5s2LbTIF"
    b"oQVHKA3i6gAkshpTXghBy3nzrJ49crHR9Aqpwiwe50oYdyW65BHipwre6+ak3BHGJ+b0FD2nBJc7eZCs6+XDH9tVsKYG7XUf"
    b"r9lBl5euCmddEYKdATNqd9+59gybP7lt5HrUz5aWTM5CjeglNVyAZurznmUaUM+BQDv/5p1+KT4KqOAScVcoARtGGkkamn0J"
    b"7rIMRo6JXQcxcz8CShDQgROkDYGf9/uGtwGA3RjxxshdwJaTJyuQ54pwNC9vNLA+e5VJvIy/haK+g/AavsZax83oVNMIHpg5"
    b"UkDuMCU4kBLig5YE0B56fS7SkC+HnScRcIUSjE8JInLzecX9sv6/99cOI4oXoIiA1rU4UIoKOLRV0O3QaEUKsH0lwSMRHnCL"
    b"Hc1eoL2g/sOt1/4PmQEJj+QEBFCmZT4XJ0LRB31CQBcASnD45IbnD03lw3q8yXaWlwIM9pjQOwerKUufSymnzA25LZyjDM1c"
    b"OL25Nqiz4Q5xcWNpdb2hgTY/NDxMATSZJuxJFneN7ZI6JgIRNCSN5r6LCnh39rS9eJ8uvWFtB+vs+23U0kPu+3fy28WbdlIA"
    b"grOQMNMFh0JAFloO3gPmigpYgBIBXnT1Tx5yj60hiuBzMp8yNvh741737JADZykAxq0tDTnI2jl4HcznIs6sIJIkhIcoIRx7"
    b"dsvu0GWuKe7LLlWEF+SOAiGYBqAJ5CSFB5jQz/eWuOjYB7Ivh9Dz7f6Eh1P9JkrlesjK8nd6TNDOQyOrCcL22u9w2omyEOXg"
    b"RTUYUuI7LaGzg4RLM5cB44a17yPLrU7gRhEK0uf4lITCiHn/XMqiq1hCEi3d2XmYroSlJIX3ojxh+429JH1nfsQ4DGWqUIoZ"
    b"k2J3sr0FnrZlztpl7FOCQ2Mqco6hXAJmwY81L8HAiQwdNfE+K1XRL/M6HxEjfR4VJRgFab3ylNID4E3Ww6XzWTVQTRgTASHl"
    b"JShY8d6zbgpX8/sk5S2XE0l5GryVk3iAZKFoaFod4MRKBY4qSghwXMdqYgrSgyhBpGe8kDyacX8Rbm5XKUAX0Qx7z/9jfIPw"
    b"nH13CEpQ6YeXIkzvfsilgwBL/HpFO0/nn/ekmTYdxv8BNsZWMQ=="
)

if __name__ == "__main__":
    main()
