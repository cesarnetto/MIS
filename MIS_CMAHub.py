# -*- coding: utf-8 -*-
"""MIS CMAHub | Python 3.9 ou superior | sem instalações adicionais.

Windows:
    py MIS_CMAHub.py
    py MIS_CMAHub.py --aprovar
    py MIS_CMAHub.py --base "C:\\Dados\\CMAHub.csv"

O painel abre no navegador. Encerre pelo terminal com Ctrl+C.
O servidor é local. Não compartilhe o script: usa dados industriais.
Importar CSV na interface mantém a prévia no navegador. Para substituir
a base de inicialização, configure ARQUIVO_CSV ou use --base.
Substitua dados/CMAHub.csv e dados/HDE.csv e pressione F5.
HDE mensal consolidado, sem rateio por máquina ou dia.
Aprovação: cole o código MIS3- do pedido, confira o remetente e o recorte
e anexe o CSV gerado à resposta no Gmail. Não há envio automático.
"""

import argparse
import csv, io, math
import json
import webbrowser

from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

# CONFIGURAÇÕES EDITÁVEIS
TITULO = "Indicadores de manutenção"
EMAIL = "cesarnetto21@gmail.com"
PASTA = Path(__file__).resolve().parent / "dados"
ARQUIVO_CSV = PASTA / "CMAHub.csv"
PLANEJAMENTO = PASTA / "HDE.csv"
PORTA = 8765


def ler_hde(arquivo):
    """Horas mensais consolidadas. Aceita planilhas brasileiras e UTF-8."""
    raw = arquivo.read_bytes()
    try:
        texto = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        texto = raw.decode("cp1252")
    meses = "jan fev mar abr mai jun jul ago set out nov dez".split()
    resultado = {}
    iniciado = False
    for n, linha in enumerate(csv.reader(io.StringIO(texto), delimiter=";"), 1):
        if not any(x.strip() for x in linha):
            continue
        if not iniciado:
            iniciado = len(linha)>1 and linha[1].strip().upper().startswith("HDE")
            continue
        try:
            mes, ano = linha[0].strip().lower().split("/")
            numero = meses.index(mes[:3])+1 if not mes.isdigit() else int(mes)
            if len(ano) not in (2,4) or not 1 <= numero <= 12:
                raise ValueError()
            chave = f"{int(ano)+(2000 if len(ano)==2 else 0):04d}-{numero:02d}"
            valor = linha[1].strip().replace(" ", "")
            if "," in valor:
                valor = valor.replace(".", "").replace(",", ".")
            horas = float(valor)
            if chave in resultado or not math.isfinite(horas) or horas < 0:
                raise ValueError()
            resultado[chave] = horas
        except (IndexError, ValueError):
            raise ValueError(f"HDE.csv: mês duplicado ou valor inválido na linha {n}") from None
    if not resultado:
        raise ValueError("HDE.csv: confira as colunas Mês e HDE (horas).")
    return resultado


def configuracao():
    try:
        hde, erro = ler_hde(PLANEJAMENTO), ""
    except (OSError, ValueError) as exc:
        hde, erro = {}, str(exc)
    config = dict(titulo=TITULO, email=EMAIL, hde=hde, erro=erro,
                  arquivo="./dados/CMAHub.csv")
    return ("const CONFIG = " + json.dumps(config)).encode()


def recursos(caminho):
    return {
        "/": ("text/html", PAGINA.encode()),
        "/aprovar": ("text/html", APROVACAO.encode()),
        "/styles.css": ("text/css", ESTILO.encode()),
        "/app.js": ("text/javascript", PAINEL.encode()),
        "/config.js": ("text/javascript", configuracao),
        "/dados/CMAHub.csv": ("application/octet-stream", caminho.read_bytes),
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
        if callable(corpo):
            try:
                corpo = corpo()
            except OSError:
                self.send_error(404, "Confira dados/CMAHub.csv")
                return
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
        paginas = recursos(Path(args.base).resolve())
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
function mesFinal(m){
 const [y,n]=m.split('-').map(Number)
 return new Date(Date.UTC(y,n,0)).toISOString().slice(0,10)
}
function horasMensais(){
 if(!from||!to||from>to||eq.value||shift.value||weekF.value||opF.value||
    !from.endsWith('-01')||to!==mesFinal(to.slice(0,7)))return 0
 let total=0
 for(let d=new Date(from);d<=new Date(to);d.setUTCMonth(d.getUTCMonth()+1)){
   const h=CONFIG.hde[d.toISOString().slice(0,7)]
   if(!Number.isFinite(h))return 0
   total+=h
 }
 return Math.round(total*10000)/10000
}

function reset(){
let dates=data.map(x=>x.d).sort();if(dates.length===1)dates.push(dates[0]); firstDate=dates[0]; lastDate=dates.at(-1)
if(mode.value==='shared' && dates.length){
 dates[0]=firstDate.slice(0,7)+'-01'
 dates[dates.length-1]=mesFinal(lastDate.slice(0,7))
}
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
let h=mode.value==='shared'?horasMensais():Number(localStorage.getItem(hours)??(mode.value==='demo'?days*(eq.value?1:5)*(shift.value?8:24):0)),up=h-sum(base)/60,valid=h>0&&up>=0
let icons=['M4 20L12 4L21 20Z M12 10V14 M12 16V18','M12 7V12L16 14 M12 2A10 10 0 1 0 12.01 2','M9 2H15M12 2V5M12 9V14L15 15M12 5A8 8 0 1 0 12.01 5','M2 12H7L10 5L14 19L17 12H22','M3 16A9 9 0 1 1 21 16 M12 15L17 9M5 20H19']
panel.innerHTML=tab?'':'<section>'+['Quebras','Tempo de parada','MTTR','MTBF','Disponibilidade'].map((t,i)=>'<article><div class=row><span class=muted>'+t+'</span><svg width=21 height=21 viewBox="0 0 24 24" fill=none stroke="'+['#ffae69','#79afff','#bf9aff','#3adcca','#3adcca'][i]+'" stroke-width="1.8" stroke-linejoin="round"><path d="'+icons[i]+'"/></svg></div><b>'+[rows.length,fmt(total)+' <i>min</i>',closed.length?fmt(sum(closed)/closed.length)+' <i>min</i>':'—',valid&&base.length?fmt(up/base.length)+' <i>h</i>':'—',valid?fmt(up/h*100)+'<i> %</i>':'—'][i]+'</b></article>').join('')+'</section><div class=row><small>HDE mensal consolidado · MTBF e disponibilidade usam todas as categorias e times.</small>'+(mode.value==='shared'?'<small>Horas planejadas · '+(h?fmt(h)+' h'+(valid?'':' · paradas acima do planejado'):'HDE indisponível para este recorte')+'</small>':'<button class=link onclick="plan()">Horas planejadas · '+(h?fmt(h)+' h':'Definir')+' ✎</button>')+'</div>'+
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
    if(!response.ok) throw Error('Confira dados/CMAHub.csv (HTTP '+response.status+')')
    const buffer=await response.arrayBuffer()
    let raw
    try { raw=new TextDecoder('utf-8',{fatal:true}).decode(buffer) }
    catch { raw=new TextDecoder('windows-1252').decode(buffer) }
    const result=parse(raw)
    shared=result.records
    warning=CONFIG.erro||'';if(result.diff) warning+=' · '+result.diff+' divergência(s) de duração. Usado Tempo min.'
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

if __name__ == "__main__":
    main()
