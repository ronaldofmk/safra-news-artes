"""Robô de artes do Safra News.

Lê um arquivo de pedido (JSON) com os posts da semana e gera uma arte 1080x1350 para cada um.

A foto de cada post pode vir de três lugares:
  "foto":          caminho de um arquivo dentro do repositório
  "foto_url":      endereço direto de uma imagem de licença livre (informe também "credito_foto")
  "foto_busca":    termo de busca no Wikimedia Commons; o robô escolhe uma foto de licença livre
                   e escreve o crédito (autor + licença) automaticamente
Sem foto, a arte usa um fundo ilustrado.

Uso: python3 modelo/gerar_artes.py pedidos/ARQUIVO.json artes/PASTA
Também grava artes/PASTA/creditos.json com o crédito de cada foto usada.
"""
import asyncio, os, base64, html, json, pathlib, re, sys, urllib.parse, urllib.request

AQUI = pathlib.Path(__file__).parent
UA = {"User-Agent": "SafraNewsBot/1.0 (https://github.com/ronaldofmk/safra-news-artes)"}

CATEGORIAS = {
    "clima":        {"nome": "CLIMA & TEMPO",      "cor": "#F08A24", "icone": "☀️"},
    "chuva":        {"nome": "CHUVA",              "cor": "#3FA7D6", "icone": "🌧️"},
    "preco":        {"nome": "MERCADO & PREÇOS",   "cor": "#F2B632", "icone": "📊"},
    "bovino":       {"nome": "BOVINOCULTURA",      "cor": "#C8553D", "icone": "🐂"},
    "caprino":      {"nome": "CAPRINOVINOCULTURA", "cor": "#8FB339", "icone": "🐐"},
    "fruticultura": {"nome": "FRUTICULTURA",       "cor": "#B5367A", "icone": "🍇"},
    "inovacao":     {"nome": "INOVAÇÃO NO AGRO",   "cor": "#2FBF71", "icone": "💡"},
    "curiosidade":  {"nome": "VOCÊ SABIA?",        "cor": "#F2B632", "icone": "🤔"},
    "resumo":       {"nome": "RESUMO DA SEMANA",   "cor": "#3FA7D6", "icone": "📰"},
}

LICENCAS_LIVRES = re.compile(r"^(CC0|CC BY(-SA)? [0-9.]+.*|CC BY(-SA)?|Public domain|PD.*)$", re.I)


def baixar(url):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read()


def limpar_html(t):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", t or "")).strip()


def buscar_commons(termo, limite=9):
    """Procura no Wikimedia Commons fotos horizontais com licença livre. Devolve lista de candidatos."""
    q = urllib.parse.urlencode({
        "action": "query", "format": "json", "generator": "search", "gsrnamespace": 6,
        "gsrsearch": f"{termo} filetype:bitmap", "gsrlimit": 40, "prop": "imageinfo",
        "iiprop": "url|size|extmetadata", "iiurlwidth": 1600})
    dados = json.loads(baixar("https://commons.wikimedia.org/w/api.php?" + q))
    paginas = sorted(dados.get("query", {}).get("pages", {}).values(), key=lambda p: p.get("index", 99))
    achados = []
    for p in paginas:
        info = (p.get("imageinfo") or [{}])[0]
        meta = info.get("extmetadata", {})
        lic = limpar_html(meta.get("LicenseShortName", {}).get("value"))
        w, h = info.get("width", 0), info.get("height", 0)
        if not LICENCAS_LIVRES.match(lic) or w < 900 or w < h:
            continue
        autor = re.split(r"\s+from\s+|\s+-\s+|,", limpar_html(meta.get("Artist", {}).get("value")))[0].strip()[:40] or "autor desconhecido"
        achados.append({"titulo": p.get("title", ""), "url": info["thumburl"],
                        "pagina": info.get("descriptionurl"),
                        "credito": f"Foto: {autor} / Wikimedia Commons ({lic})"})
        if len(achados) >= limite:
            break
    return achados


def candidatos_do_post(p):
    vistos, lista = set(), []
    for termo in [p["foto_busca"]] + p.get("foto_busca_alternativas", []):
        try:
            for c in buscar_commons(termo):
                if c["url"] not in vistos and len(lista) < 9:
                    vistos.add(c["url"]); c["busca"] = termo; lista.append(c)
        except Exception as erro:
            print("busca falhou:", termo, erro)
    return lista


def folha_de_candidatos(lista, destino):
    """Monta uma folha 3x3 numerada com as fotos candidatas, para revisão."""
    from PIL import Image, ImageDraw, ImageFont
    import io
    folha = Image.new("RGB", (1200, 900), "white")
    d = ImageDraw.Draw(folha)
    try:
        fonte = ImageFont.truetype(str(AQUI / "fontes" / "Montserrat.ttf"), 40)
    except Exception:
        fonte = None
    for i, c in enumerate(lista):
        try:
            im = Image.open(io.BytesIO(baixar(c["url"]))).convert("RGB")
        except Exception:
            continue
        im.thumbnail((400, 300)); x, y = (i % 3) * 400, (i // 3) * 300
        folha.paste(im, (x, y))
        d.rectangle([x, y, x + 60, y + 55], fill="black")
        d.text((x + 15, y + 5), str(i + 1), fill="yellow", font=fonte)
    folha.save(destino)


def obter_foto(p, raiz, pasta_cand):
    """Devolve (bytes, crédito, origem). Também grava candidatos quando há foto_busca."""
    if p.get("foto"):
        c = raiz / p["foto"]
        if c.exists():
            return c.read_bytes(), p.get("credito_foto", ""), None
    if p.get("foto_url"):
        return baixar(p["foto_url"]), p.get("credito_foto", ""), p["foto_url"]
    if p.get("foto_busca"):
        arq_json = pasta_cand / f"{p['id']}.json"
        if arq_json.exists():
            lista = json.loads(arq_json.read_text(encoding="utf-8"))
        else:
            lista = candidatos_do_post(p)
            pasta_cand.mkdir(parents=True, exist_ok=True)
            arq_json.write_text(json.dumps(lista, ensure_ascii=False, indent=2), encoding="utf-8")
            if lista:
                folha_de_candidatos(lista, pasta_cand / f"{p['id']}.png")
        escolha = int(p.get("foto_escolha", 1)) - 1
        if 0 <= escolha < len(lista):
            c = lista[escolha]
            return baixar(c["url"]), c["credito"], c["pagina"]
    return None, "", None


TEMPLATE = """<!DOCTYPE html><html><head><meta charset="utf-8"><style>
@font-face{font-family:'Montserrat';src:url('{arquivo_fonte}') format('truetype');font-weight:100 900}
*{margin:0;padding:0;box-sizing:border-box}
body{width:1080px;height:1350px;font-family:'Montserrat',sans-serif;background:#0E3B2C;color:#F7F1E3;overflow:hidden;position:relative}
.bg{position:absolute;inset:0;background:radial-gradient(circle at 85% 12%,{cor}33 0,transparent 38%),repeating-linear-gradient(135deg,rgba(255,255,255,.025) 0 2px,transparent 2px 26px)}
.foto{position:absolute;left:0;right:0;top:0;height:640px;background-size:cover;background-position:center}
.foto:after{content:"";position:absolute;inset:0;background:linear-gradient(180deg,rgba(14,59,44,.15) 0%,rgba(14,59,44,0) 35%,rgba(14,59,44,.85) 85%,#0E3B2C 100%)}
.credito{position:absolute;right:28px;top:596px;max-width:760px;text-align:right;font-size:17px;font-weight:500;color:#ffffffcc;z-index:2;text-shadow:0 1px 3px #000}
.wrap{position:relative;height:100%;padding:72px 80px;display:flex;flex-direction:column}
header{display:flex;align-items:center;justify-content:space-between}
.selo{background:#fff;border-radius:22px;padding:14px 22px;box-shadow:0 8px 24px rgba(0,0,0,.25)}
.selo img{height:70px;display:block}
.data{font-size:26px;font-weight:600;background:rgba(0,0,0,.45);padding:10px 18px;border-radius:12px}
.chip{margin-top:420px;align-self:flex-start;background:{cor};color:#0E3B2C;font-weight:800;font-size:28px;letter-spacing:3px;padding:14px 28px;border-radius:999px}
h1{margin-top:28px;font-size:{tam_titulo}px;line-height:1.08;font-weight:900;letter-spacing:-1px}
.destaque{margin-top:30px;display:flex;align-items:center;gap:28px}
.icone{font-size:90px;line-height:1;font-family:'Noto Color Emoji'}
.numero{font-size:{tam_numero}px;font-weight:900;color:{cor};line-height:1}
.legenda-num{font-size:30px;font-weight:600;opacity:.85;margin-top:8px}
ul{margin-top:30px;list-style:none;display:flex;flex-direction:column;gap:14px}
li{font-size:31px;line-height:1.3;font-weight:500;padding-left:44px;position:relative}
li:before{content:"";position:absolute;left:0;top:13px;width:20px;height:20px;border-radius:50%;background:{cor}}
footer{margin-top:auto;display:flex;justify-content:space-between;align-items:flex-end;font-size:24px;font-weight:600}
.fonte{opacity:.75;max-width:72%}
.cred{font-size:17px;font-weight:500;margin-top:6px;opacity:.85}
.arroba{color:#F2B632;font-weight:800;font-size:28px}
</style></head><body>
<div class="bg"></div><div class="foto" style="{estilo_foto}"></div>
<div class="wrap">
 <header><div class="selo"><img src="{logo}"></div><div class="data">{data}</div></header>
 <div class="chip">{categoria}</div>
 <h1>{titulo}</h1>
 <div class="destaque"><div class="icone">{icone}</div>
  <div><div class="numero">{numero}</div><div class="legenda-num">{legenda_numero}</div></div></div>
 <ul>{itens}</ul>
 <footer><div class="fonte">Fonte: {fonte}<div class="cred">{credito}</div></div><div class="arroba">{arroba}</div></footer>
</div></body></html>"""

SEM_FOTO = ("background:radial-gradient(circle at 75% 45%,#FFD36B 0 70px,#F5A142 71px,"
            "#E8772E 30%,#9C3D1F 70%,#5a2412 100%)")


def data_url(b, mime):
    return f"data:{mime};base64," + base64.b64encode(b).decode()


def montar_html(p, arroba, foto, credito):
    cat = CATEGORIAS[p["categoria"]]
    e = html.escape
    estilo = f"background-image:url({data_url(foto, 'image/jpeg')})" if foto else SEM_FOTO
    trocas = {
        "{arquivo_fonte}": data_url((AQUI / "fontes" / "Montserrat.ttf").read_bytes(), "font/ttf"),
        "{cor}": cat["cor"],
        "{tam_titulo}": "68" if len(p["titulo"]) <= 40 else "58",
        "{tam_numero}": "88" if len(p.get("numero", "")) <= 8 else "72",
        "{estilo_foto}": estilo,
        "{credito}": e(credito),
        "{logo}": data_url((AQUI / "logo.png").read_bytes(), "image/png"),
        "{data}": e(p["data"]),
        "{categoria}": cat["nome"],
        "{titulo}": e(p["titulo"]),
        "{icone}": p.get("icone") or cat["icone"],
        "{numero}": e(p.get("numero", "")),
        "{legenda_numero}": e(p.get("legenda_numero", "")),
        "{itens}": "".join(f"<li>{e(i)}</li>" for i in p["itens"][:3]),
    }
    out = TEMPLATE
    for k, v in trocas.items():
        if v is not None:
            out = out.replace(k, v)
    return (out.replace("Fonte: {fonte}", "Fonte: " + e(p["fonte"]))
               .replace("{arroba}", e(arroba)))


async def main(arq, saida):
    raiz = AQUI.parent
    dados = json.loads(pathlib.Path(arq).read_text(encoding="utf-8"))
    saida = pathlib.Path(saida); saida.mkdir(parents=True, exist_ok=True)
    creditos = {}
    from playwright.async_api import async_playwright
    async with async_playwright() as pw:
        nav = await pw.chromium.launch(executable_path=os.environ.get("CHROME") or None)
        pag = await nav.new_page(viewport={"width": 1080, "height": 1350})
        for p in dados["posts"]:
            foto, credito, origem = obter_foto(p, raiz, raiz / "candidatos" / pathlib.Path(arq).stem)
            await pag.set_content(montar_html(p, dados.get("arroba", "@safranews"), foto, credito))
            await pag.wait_for_timeout(400)
            destino = saida / f"{p['id']}.png"
            await pag.screenshot(path=str(destino))
            creditos[p["id"]] = {"credito_foto": credito, "origem_foto": origem}
            print(destino, "|", credito or "sem foto")
        await nav.close()
    (saida / "creditos.json").write_text(json.dumps(creditos, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    asyncio.run(main(sys.argv[1], sys.argv[2]))
