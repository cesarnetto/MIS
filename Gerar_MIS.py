import csv, io, json, math
from pathlib import Path
p = Path(__file__).resolve().parent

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

def fonte(nome):
    return (p/'src'/nome).read_text(encoding='utf-8')

if __name__=='__main__':
    raw=(p/'dados/CMAHub.csv').read_bytes()
    try:
        texto=raw.decode('utf-8-sig')
    except UnicodeDecodeError:
        texto=raw.decode('cp1252')
    texto=texto.replace('\r\n','\n').replace('\r','\n')
    hde=ler_hde(p/'dados/HDE.csv')
    js=fonte('app.js').replace('{{HDE}}',json.dumps(hde)).replace('{{CSV}}',json.dumps(texto,ensure_ascii=False).replace('<',r'\u003c'))
    html=fonte('modelo.html').replace('{{CSS}}',fonte('styles.css')).replace('{{JS}}',js)
    (p/'index.html').write_bytes(html.encode('utf-8'))
    print('Painel gerado:',p/'index.html')
