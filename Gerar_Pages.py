"""Execute ao lado de MIS_CMAHub.py, fora do GitHub. Apenas o HTML final é para publicação."""
import csv, io, json, sys, math
from datetime import datetime
from pathlib import Path

RAIZ = Path(__file__).resolve().parent
DADOS = RAIZ / 'dados'

def linhas(nome):
    raw = (DADOS / nome).read_bytes()
    try:
        texto = raw.decode('utf-8-sig')
    except UnicodeDecodeError:
        texto = raw.decode('cp1252')
    return csv.reader(io.StringIO(texto), delimiter=';')

def numero(valor):
    valor = valor.strip()
    if ',' in valor:
        valor = valor.replace('.', '').replace(',', '.')
    n = float(valor)
    if n < 0 or not math.isfinite(n):
        raise ValueError('Tempo inválido')
    return n

def resumo():
    totais = {}
    hde = {}
    meses = 'jan fev mar abr mai jun jul ago set out nov dez'.split()
    for r in linhas('HDE.csv'):
        if not r or not any(r) or '/' not in r[0]:
            continue
        m,a = r[0].lower().strip().split('/')
        mes = int(m) if m.isdigit() else meses.index(m[:3])+1
        ano = int(a)+(2000 if len(a)==2 else 0)
        k = datetime(ano,mes,1).strftime('%Y-%m')
        if k in hde:
            raise ValueError('Mês repetido em HDE.csv')
        hde[k] = numero(r[1])
    if not hde:
        raise ValueError('HDE.csv sem períodos válidos')
    dados = linhas('CMAHub.csv')
    cab = [v.strip().casefold() for v in next(dados)]
    i,j,f = [cab.index(v) for v in ('data de início','tempo (min)','data de término')]
    for r in dados:
        if not any(r):
            continue
        k = datetime.strptime(r[i].strip(),'%d/%m/%Y').strftime('%Y-%m')
        v = totais.setdefault(k,[0,0,0,0])
        t = numero(r[j])
        v[0]+=1
        v[1]+=t
        if r[f].strip():
            v[2]+=1
            v[3]+=t
    if not totais:
        raise ValueError('Base vazia')
    # Apenas mês e totais numéricos. Nenhuma coluna textual é publicada.
    return [[k,*v,hde.get(k)] for k,v in sorted(totais.items())]

HTML = """<!doctype html><html lang="pt-BR"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>MIS | Indicadores mensais</title>
<style>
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

.colunas{display:flex;align-items:end;height:230px;gap:12px;overflow:auto;padding-top:16px}.mes{flex:1;min-width:50px;text-align:center;color:#abbacd;font-size:12px}.mes div{background:var(--a);margin:9px auto;width:60%;max-width:52px;border-radius:5px 5px 0 0}td,th{text-align:right}td:first-child,th:first-child{text-align:left}</style>
<header><nav><svg width="36" height="36" viewBox="0 0 36 36"><rect width="36" height="36" rx="9" fill="#39dfcb"/><path d="M4 19H11L15 9L21 27L25 17H32" fill="none" stroke="#09212b" stroke-width="3"/></svg><strong>MIS</strong><small>Maintenance Intelligence System</small><span class=push>Somente consulta</span></nav></header>
<main><div class="row title"><h1>Indicadores de manutenção</h1></div><article class=filters><label>De<select id=inicio></select></label><label>Até<select id=fim></select></label><button class=link id=limpar>Limpar filtros</button></article>
<section id=cards></section><article><h2>Evolução de quebras</h2><div class=colunas id=grafico></div></article>
<article style="margin-top:16px;overflow:auto"><h2>Resumo mensal</h2><br><table id=tabela></table><p><small>Todos os times · MTTR considera paradas concluídas. Os cálculos usam os meses com registros.</small></p></article></main>
<script>
const dados=__DADOS__, nomes=['Quebras','Parada (min)','MTTR (min)','MTBF (h)','Disponibilidade'];
const rot=k=>k.slice(5)+'/'+k.slice(0,4), fmt=n=>n.toLocaleString('pt-BR',{maximumFractionDigits:2});
function kpis([k,n,m,c,t,h]){
 const u=h-m/60,ok=h>0&&u>=0;
 return [fmt(n),fmt(m),c?fmt(t/c):'—',ok&&n?fmt(u/n):'—',ok?fmt(100*u/h)+'%':'—']
}
function atualizar(){
 const a=dados.filter(x=>x[0]>=inicio.value&&x[0]<=fim.value);
 const total=a.reduce((s,x)=>s.map((v,i)=>i===0?'':v+x[i]),['',0,0,0,0,0]);
 if(a.some(x=>x[5]==null))total[5]=null;
 cards.innerHTML=kpis(total).map((v,i)=>'<article><small>'+nomes[i]+'</small><b>'+v+'</b></article>').join('');
 const max=Math.max(...a.map(x=>x[1]));
 grafico.innerHTML=a.map(x=>'<div class=mes>'+fmt(x[1])+'<div style="height:'+155*x[1]/max+'px"></div>'+rot(x[0])+'</div>').join('');
 tabela.innerHTML='<tr><th>Mês</th>'+nomes.map(n=>'<th>'+n+'</th>').join('')+'</tr>'+a.map(x=>'<tr><td>'+rot(x[0])+'</td>'+kpis(x).map(v=>'<td>'+v+'</td>').join('')+'</tr>').join('')
}
inicio.innerHTML=fim.innerHTML=dados.map(x=>'<option value="'+x[0]+'">'+rot(x[0])+'</option>').join('');
inicio.onchange=()=>{if(inicio.value>fim.value)fim.value=inicio.value;atualizar()};
fim.onchange=()=>{if(fim.value<inicio.value)inicio.value=fim.value;atualizar()};
limpar.onclick=()=>{inicio.selectedIndex=0;fim.selectedIndex=dados.length-1;atualizar()};limpar.onclick()
</script></html>"""

def gerar(dados,destino):
    destino.mkdir(exist_ok=True)
    arquivo=destino/'index.html'
    arquivo.write_text(HTML.replace('__DADOS__',json.dumps(dados,allow_nan=False)),encoding='utf-8')
    print(arquivo)

if __name__=='__main__':
    if '--demo' in sys.argv:
        gerar([['2026-%02d'%i,10+i,120+i*10,10+i,120+i*10,150] for i in range(1,13)],RAIZ/'demonstracao')
    else:
        dados=resumo()
        print('Meses:',len(dados),'| Registros:',sum(x[1] for x in dados))
        print('O HTML contém os totais mensais e as horas planejadas. Todos poderão copiá-los.')
        if input('Para gerar o arquivo local, digite GERAR: ').strip()=='GERAR':
            gerar(dados,RAIZ/'publicar')
