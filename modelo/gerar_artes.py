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
    "safra":        {"nome": "SAFRA & GRÃOS",      "cor": "#2FBF71", "icone": "🌽"},
    "exportacao":   {"nome": "EXPORTAÇÃO",         "cor": "#2FBF71", "icone": "🚢"},
    "agenda":       {"nome": "AGENDA DO AGRO",     "cor": "#2FBF71", "icone": "📅"},
    "regras":       {"nome": "LEIS & REGRAS",      "cor": "#2FBF71", "icone": "📜"},
    "credito":      {"nome": "CRÉDITO RURAL",      "cor": "#2FBF71", "icone": "🏦"},
    "piscicultura": {"nome": "PISCICULTURA",       "cor": "#2FBF71", "icone": "🐟"},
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
    import time
    dados = {}
    for tentativa in range(4):
        try:
            dados = json.loads(baixar("https://commons.wikimedia.org/w/api.php?" + q))
        except Exception as erro:
            print("commons erro:", termo, erro)
            dados = {}
        if "query" in dados:
            break
        print("commons sem resultado/erro:", termo, str(dados)[:200])
        time.sleep(5 * (tentativa + 1))
    time.sleep(1)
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
body{width:1080px;height:1350px;font-family:'Montserrat',sans-serif;overflow:hidden;position:relative;background:#0B2A1E;color:#fff}
.foto{position:absolute;inset:0;background-size:cover;background-position:center}
.sh{position:absolute;inset:0;background:linear-gradient(180deg,rgba(0,0,0,.55) 0%,rgba(0,0,0,0) 22%,rgba(0,0,0,0) 38%,rgba(10,40,28,.92) 62%,#0B2A1E 100%)}
.wm{position:absolute;right:-90px;bottom:150px;width:560px;opacity:.20}
.top{position:absolute;top:56px;left:0;right:0;text-align:center}
.top img{height:128px;filter:drop-shadow(0 6px 18px rgba(0,0,0,.5));background:#fff;padding:15px 29px;border-radius:26px}
body.logo-sem-fundo .top img{height:150px;background:none;padding:0;border-radius:0;filter:drop-shadow(0 3px 10px rgba(0,0,0,.8)) drop-shadow(0 0 3px rgba(0,0,0,.9))}
.bx{position:absolute;left:80px;right:80px;bottom:70px}
.k{display:inline-block;background:#2FBF71;color:#16271E;font-weight:800;letter-spacing:4px;font-size:26px;padding:12px 26px;border-radius:8px}
h1{font-size:{tam_titulo}px;line-height:1.05;font-weight:900;margin:26px 0 22px}
.n{font-size:30px;font-weight:600;opacity:.95}.n b{color:#2FBF71;font-size:44px;font-weight:900}
ul{list-style:none}li{font-size:30px;margin-top:10px;opacity:.95}li:before{content:"\\25B8  ";color:#2FBF71}
.ft{display:flex;justify-content:space-between;align-items:center;margin-top:34px;padding-top:22px;border-top:2px solid #ffffff33;font-size:21px}
.ft .fonte{opacity:.85}.ft small{opacity:.8;font-size:17px}
.ft b{font-size:30px}
</style></head><body class="{classe_logo}">
<div class="foto" style="{estilo_foto}"></div><div class="sh"></div><img class="wm" src="{folha}">
<div class="top"><img src="{logo}"></div>
<div class="bx"><span class="k">{categoria}</span><h1>{titulo}</h1>
<div class="n"><b>{numero}</b> {legenda_numero}</div><ul>{itens}</ul>
<div class="ft"><div class="fonte">Fonte: {fonte}<br><small>{credito}</small></div><b>{arroba}</b></div></div>
</body></html>"""

TEMPLATE_STORY = """<!DOCTYPE html><html><head><meta charset="utf-8"><style>
@font-face{font-family:'Montserrat';src:url('{arquivo_fonte}') format('truetype');font-weight:100 900}
*{margin:0;padding:0;box-sizing:border-box}
body{width:1080px;height:1920px;font-family:'Montserrat',sans-serif;overflow:hidden;position:relative;background:#0B2A1E;color:#fff}
.foto{position:absolute;inset:0;background-size:cover;background-position:center}
.sh{position:absolute;inset:0;background:linear-gradient(180deg,rgba(0,0,0,.55) 0%,rgba(0,0,0,0) 14%,rgba(0,0,0,0) 20%,rgba(10,40,28,.55) 32%,rgba(10,40,28,.93) 42%,#0B2A1E 100%)}
.wm{position:absolute;right:-110px;bottom:520px;width:640px;opacity:.20}
.top{position:absolute;top:250px;left:0;right:0;text-align:center}
.top img{height:150px;filter:drop-shadow(0 6px 18px rgba(0,0,0,.5));background:#fff;padding:18px 34px;border-radius:30px}
body.logo-sem-fundo .top img{height:176px;background:none;padding:0;border-radius:0;filter:drop-shadow(0 3px 10px rgba(0,0,0,.8)) drop-shadow(0 0 3px rgba(0,0,0,.9))}
.bx{position:absolute;left:80px;right:80px;bottom:500px}
.k{display:inline-block;background:#2FBF71;color:#16271E;font-weight:800;letter-spacing:4px;font-size:30px;padding:14px 30px;border-radius:8px}
h1{font-size:{tam_titulo_story}px;line-height:1.04;font-weight:900;margin:26px 0 22px}
.n{font-size:36px;font-weight:600}.n b{display:block;color:#2FBF71;font-size:{tam_numero_story}px;font-weight:900;line-height:1.05}
ul{list-style:none;margin-top:18px}li{font-size:34px;margin-top:14px;opacity:.95}li:before{content:"\\25B8  ";color:#2FBF71}
.cta{position:absolute;left:0;right:0;bottom:375px;text-align:center}
.cta span{display:inline-block;background:#fff;color:#16271E;font-weight:800;font-size:32px;padding:18px 40px;border-radius:999px;box-shadow:0 8px 24px rgba(0,0,0,.35)}
.cta span b{color:#1E7D48}
.ft{position:absolute;left:80px;right:80px;bottom:260px;display:flex;justify-content:space-between;align-items:flex-end;font-size:21px}
.ft .fonte{opacity:.85}.ft small{opacity:.8;font-size:17px}
.ft b{font-size:32px}
</style></head><body class="{classe_logo}">
<div class="foto" style="{estilo_foto}"></div><div class="sh"></div><img class="wm" src="{folha}">
<div class="top"><img src="{logo}"></div>
<div class="bx"><span class="k">{categoria}</span><h1>{titulo}</h1>
<div class="n"><b>{numero}</b>{legenda_numero}</div><ul>{itens}</ul></div>
<div class="cta"><span>Leia a matéria completa no <b>feed</b> 👆</span></div>
<div class="ft"><div class="fonte">Fonte: {fonte}<br><small>{credito}</small></div><b>{arroba}</b></div>
</body></html>"""

SEM_FOTO = ("background:radial-gradient(circle at 75% 45%,#FFD36B 0 70px,#F5A142 71px,"
            "#E8772E 30%,#9C3D1F 70%,#5a2412 100%)")


def data_url(b, mime):
    return f"data:{mime};base64," + base64.b64encode(b).decode()


def estilo_logo(p, foto):
    """'fundo' (selo branco) ou 'sem-fundo'. Automático: topo claro da foto pede o selo branco."""
    escolha = p.get("logo_estilo", "auto")
    if escolha in ("fundo", "sem-fundo"):
        return escolha
    if not foto:
        return "sem-fundo"
    try:
        from PIL import Image, ImageStat
        import io
        im = Image.open(io.BytesIO(foto)).convert("L")
        w, h = im.size
        topo = im.crop((int(w * .25), 0, int(w * .75), int(h * .30)))
        return "fundo" if ImageStat.Stat(topo).mean[0] > 150 else "sem-fundo"
    except Exception:
        return "fundo"


def montar_html(p, arroba, foto, credito, formato="feed"):
    cat = CATEGORIAS[p["categoria"]]
    e = html.escape
    if foto and p.get("foto_inteira"):
        topo = int(p.get("foto_topo_story", 0)) if formato == "story" else int(p.get("foto_topo", 150))
        estilo = (f"background-image:url({data_url(foto, 'image/jpeg')});background-size:100% auto;"
                  f"background-repeat:no-repeat;background-position:center {topo}px")
    else:
      estilo = (f"background-image:url({data_url(foto, 'image/jpeg')});background-position:{p.get('foto_posicao', 'center')};top:-{int(p.get('foto_subir', 0) * (1.9 if formato == 'story' else 1))}px;bottom:{int(p.get('foto_subir', 0) * (1.9 if formato == 'story' else 1))}px" if foto else SEM_FOTO)
    trocas = {
        "{arquivo_fonte}": data_url((AQUI / "fontes" / "Montserrat.ttf").read_bytes(), "font/ttf"),
        "{cor}": cat["cor"],
        "{tam_titulo}": "84" if len(p["titulo"]) <= 40 else ("76" if len(p["titulo"]) <= 60 else "66"),
        "{folha}": data_url((AQUI / "folha.png").read_bytes(), "image/png"),
        "{tam_numero}": "88" if len(p.get("numero", "")) <= 8 else "72",
        "{estilo_foto}": estilo,
        "{credito}": e(credito),
        "{classe_logo}": "logo-" + estilo_logo(p, foto),
        "{logo}": data_url((AQUI / ("logo.png" if estilo_logo(p, foto) == "fundo" else "logo_clara.png")).read_bytes(), "image/png"),
        "{tam_titulo_story}": "96" if len(p["titulo"]) <= 40 else ("86" if len(p["titulo"]) <= 60 else "76"),
        "{tam_numero_story}": "110" if len(p.get("numero", "")) <= 8 else "90",
        "{data}": e(p["data"]),
        "{categoria}": cat["nome"],
        "{titulo}": e(p["titulo"]),
        "{icone}": p.get("icone") or cat["icone"],
        "{numero}": e(p.get("numero", "")),
        "{legenda_numero}": e(p.get("legenda_numero", "")),
        "{itens}": "".join(f"<li>{e(i)}</li>" for i in p["itens"][:3]),
    }
    out = TEMPLATE_STORY if formato == "story" else TEMPLATE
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
            arroba = dados.get("arroba", "@safranews_")
            await pag.set_viewport_size({"width": 1080, "height": 1350})
            await pag.set_content(montar_html(p, arroba, foto, credito))
            await pag.wait_for_timeout(400)
            destino = saida / f"{p['id']}.png"
            await pag.screenshot(path=str(destino))
            await pag.set_viewport_size({"width": 1080, "height": 1920})
            foto_st = (raiz / p["foto_story"]).read_bytes() if p.get("foto_story") else foto
            await pag.set_content(montar_html(p, arroba, foto_st, credito, "story"))
            await pag.wait_for_timeout(400)
            await pag.screenshot(path=str(saida / f"{p['id']}-story.png"))
            creditos[p["id"]] = {"credito_foto": credito, "origem_foto": origem}
            print(destino, "|", credito or "sem foto")
        await nav.close()
    (saida / "creditos.json").write_text(json.dumps(creditos, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    asyncio.run(main(sys.argv[1], sys.argv[2]))
