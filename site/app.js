const $=id=>document.getElementById(id),esc=x=>String(x??'').replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('"','&quot;'),fmt=x=>x.toLocaleString('pt-BR',{maximumFractionDigits:2}),date=(n=0)=>{let d=new Date();d.setDate(d.getDate()-n);return new Date(+d-d.getTimezoneOffset()*60000).toISOString().slice(0,16)},day=n=>date(n).slice(0,10),br=d=>d.split('-').reverse().join('/'),types=['Mecânica','Elétrica','Automação','Pneumática','Hidráulica','Outros'],turns=['1º turno','2º turno','3º turno'],states=['Em aberto','Concluída'],names=['Prensa 01','Esteira 02','Injetora 03','Compressor 01','Robô 02'],titles=['Desgaste do rolamento','Falha no inversor','Sensor sem sinal','Vazamento de ar','Baixa pressão hidráulica']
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
