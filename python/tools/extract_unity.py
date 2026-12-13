#!/usr/bin/env python3
"""
Extrator Unity -> Python  (Super Sparty Bros.)

Lê o projeto Unity (versão 2018.1, YAML em texto) e gera tudo que o port em
Python precisa, para que o jogo rode SEM o Unity instalado:

    python/assets/sprites/*.png     sprites (PSD convertido, sprite sheets fatiados)
    python/assets/audio/*           músicas e efeitos sonoros (cópia)
    python/assets/fonts/*           fonte do jogo (cópia)
    python/assets/levels/*.json     níveis em coordenadas de mundo (unidades Unity)

Só é necessário rodar de novo se você mudar algo no projeto Unity.
Dependências (apenas para este script): pyyaml, psd-tools, pillow.

    pip install pyyaml psd-tools pillow
    python python/tools/extract_unity.py

Como funciona, em uma frase: o Unity 2018.1 guarda cada cena como uma lista de
objetos YAML; instâncias de prefab aparecem como um objeto "Prefab" com uma lista
de *modificações* (posição, nome...) em relação ao arquivo .prefab original.
Aqui resolvemos as duas camadas e calculamos a posição final de cada objeto
percorrendo a hierarquia de Transforms (sem rotações neste projeto).
"""
import glob
import json
import os
import re
import shutil
import sys

import yaml
from psd_tools import PSDImage

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.normpath(os.path.join(HERE, ".."))                 # python/
ROOT = os.path.normpath(os.path.join(OUT, ".."))                 # raiz do repositório
ASSETS = os.path.join(ROOT, "Assets")

# Ordem das "sorting layers" definida em ProjectSettings/TagManager.asset
SORTING_ORDER = {1957124031: 0,   # Background
                 3754034515: 1,   # Midground
                 0: 2,            # Default
                 1281822199: 3,   # Enemy
                 2516222761: 4,   # player
                 1846878177: 5,   # Foreground
                 1839313723: 6}   # StunnedEnemy
DEFAULT_SORT = 2                   # IDs desconhecidos (camada apagada) caem em "Default"


# --------------------------------------------------------------------------- YAML
def load_unity_yaml(path):
    """Carrega um .unity/.prefab/.anim e devolve {fileID: (tipo, nome_do_tipo, corpo)}."""
    text = open(path, encoding="utf-8").read()
    text = text.replace("%TAG !u! tag:unity3d.com,2011:", "")
    parts = re.split(r"^--- !u!(\d+) &(\d+)(?: stripped)?\n", text, flags=re.M)
    docs = {}
    for i in range(1, len(parts), 3):
        body = yaml.safe_load(parts[i + 2])
        kind = next(iter(body))
        docs[int(parts[i + 1])] = (int(parts[i]), kind, body[kind])
    return docs


# ------------------------------------------------------------------ GUID -> arquivo
GUID2PATH = {}
for meta in glob.glob(os.path.join(ASSETS, "**", "*.meta"), recursive=True):
    m = re.search(r"^guid: (\w+)", open(meta, encoding="utf-8-sig", errors="ignore").read(), flags=re.M)
    if m:
        GUID2PATH[m.group(1)] = os.path.relpath(meta[:-5], ROOT)

_prefab_cache = {}


def prefab_docs(rel):
    if rel not in _prefab_cache:
        _prefab_cache[rel] = load_unity_yaml(os.path.join(ROOT, rel))
    return _prefab_cache[rel]


def vec(d):
    return [d["x"], d["y"], d["z"]]


# ------------------------------------------------------------------ nomes de sprite
_sheet_cache = {}


def sprite_name(ref):
    """Converte uma referência {guid, fileID} de sprite no nome do PNG exportado."""
    if not ref or "guid" not in ref:
        return None
    rel = GUID2PATH.get(ref["guid"])
    if not rel:
        return None
    stem = os.path.splitext(os.path.basename(rel))[0]
    meta_path = os.path.join(ROOT, rel + ".meta")
    if meta_path not in _sheet_cache:
        meta = yaml.safe_load(open(meta_path, encoding="utf-8-sig").read())
        ti = meta.get("TextureImporter", {})
        _sheet_cache[meta_path] = (ti.get("fileIDToRecycleName", {}) or {},
                                   (ti.get("spriteSheet", {}) or {}).get("sprites") or [],
                                   ti.get("spritePixelsToUnits", 100))
    recycle, sheet, _ = _sheet_cache[meta_path]
    if sheet:                                   # PSD com vários sprites (ex.: Sparty.psd)
        wanted = recycle.get(ref["fileID"])
        if wanted in [s["name"] for s in sheet]:
            return wanted
    return stem


def export_sprite(rel_psd, out_dir, ppu_table):
    """Converte um PSD em PNG(s). Retorna a lista de nomes gerados."""
    psd = PSDImage.open(os.path.join(ROOT, rel_psd))
    img = psd.composite().convert("RGBA")
    meta = yaml.safe_load(open(os.path.join(ROOT, rel_psd + ".meta"), encoding="utf-8-sig").read())
    ti = meta["TextureImporter"]
    ppu = ti.get("spritePixelsToUnits", 100)
    stem = os.path.splitext(os.path.basename(rel_psd))[0]
    sheet = (ti.get("spriteSheet", {}) or {}).get("sprites") or []
    names = []
    # Platform.psd traz um sprite sheet "fantasma" herdado de outro arquivo (fora da imagem);
    # só fatiamos se os retângulos couberem dentro da imagem.
    valid = [s for s in sheet if s["rect"]["x"] + s["rect"]["width"] <= img.width
             and s["rect"]["y"] + s["rect"]["height"] <= img.height]
    if valid:
        for s in valid:
            r = s["rect"]
            top = img.height - (r["y"] + r["height"])      # Unity: origem embaixo-esquerda
            crop = img.crop((r["x"], top, r["x"] + r["width"], top + r["height"]))
            crop.save(os.path.join(out_dir, s["name"] + ".png"))
            ppu_table[s["name"]] = ppu
            names.append(s["name"])
    else:
        img.save(os.path.join(out_dir, stem + ".png"))
        ppu_table[stem] = ppu
        names.append(stem)
    return names


# ------------------------------------------------------------------ cena resolvida
class Scene:
    """Cena Unity com instâncias de prefab resolvidas em coordenadas de mundo."""

    def __init__(self, name):
        self.name = name
        self.d = load_unity_yaml(os.path.join(ASSETS, "_Scenes", name + ".unity"))
        self.stripped_t = {}      # transform "stripped" da cena -> (id do Prefab, id do transform no .prefab)
        self.stripped_go = {}     # idem para GameObjects
        for k, (_, kind, b) in self.d.items():
            if b.get("m_PrefabInternal", {}).get("fileID", 0):
                if kind == "Transform":
                    self.stripped_t[k] = (b["m_PrefabInternal"]["fileID"], b["m_PrefabParentObject"]["fileID"])
                elif kind == "GameObject":
                    self.stripped_go[k] = (b["m_PrefabInternal"]["fileID"], b["m_PrefabParentObject"]["fileID"])
        self._tw, self._inst = {}, {}

    def tworld(self, tid):
        """Posição/escala de mundo de um Transform da cena (nativo ou de instância de prefab)."""
        if tid == 0:
            return [0, 0, 0], [1, 1, 1]
        if tid in self._tw:
            return self._tw[tid]
        if tid in self.stripped_t:
            pid, ftid = self.stripped_t[tid]
            r = self.instance(pid)["tworld"][ftid]
        else:
            b = self.d[tid][2]
            p, s = vec(b["m_LocalPosition"]), vec(b["m_LocalScale"])
            wp, ws = self.tworld(b["m_Father"]["fileID"])
            r = ([wp[0] + p[0] * ws[0], wp[1] + p[1] * ws[1], wp[2] + p[2]],
                 [ws[0] * s[0], ws[1] * s[1], ws[2] * s[2]])
        self._tw[tid] = r
        return r

    def instance(self, pid):
        """Resolve uma instância de prefab (aplica as modificações da cena sobre o .prefab)."""
        if pid in self._inst:
            return self._inst[pid]
        b = self.d[pid][2]
        rel = GUID2PATH[b["m_ParentPrefab"]["guid"]]
        pf = prefab_docs(rel)
        mods = {}
        for m in b["m_Modification"]["m_Modifications"]:
            mods.setdefault(m["target"]["fileID"], {})[m["propertyPath"]] = m["value"]
        pw, ps = self.tworld(b["m_Modification"]["m_TransformParent"]["fileID"])
        tr = {k: bb for k, (_, n, bb) in pf.items() if n == "Transform"}
        tw = {}

        def world(k):
            if k in tw:
                return tw[k]
            bb = tr[k]
            p, s = vec(bb["m_LocalPosition"]), vec(bb["m_LocalScale"])
            for prop, val in mods.get(k, {}).items():
                if prop.startswith("m_LocalPosition."):
                    p["xyz".index(prop[-1])] = float(val)
                if prop.startswith("m_LocalScale."):
                    s["xyz".index(prop[-1])] = float(val)
            f = bb["m_Father"]["fileID"]
            wp, ws = world(f) if f in tr else (pw, ps)
            tw[k] = ([wp[0] + p[0] * ws[0], wp[1] + p[1] * ws[1], wp[2] + p[2]],
                     [ws[0] * s[0], ws[1] * s[1], ws[2] * s[2]])
            return tw[k]

        for k in tr:
            world(k)
        nodes = {}
        for gid, (_, n, gb) in pf.items():
            if n != "GameObject":
                continue
            comps = {}
            for c in gb["m_Component"]:
                cid = c["component"]["fileID"]
                comps[pf[cid][1]] = (cid, pf[cid][2])
            name = mods.get(gid, {}).get("m_Name", gb["m_Name"])
            layer = int(mods.get(gid, {}).get("m_Layer", gb["m_Layer"]))
            nodes[gid] = dict(pid=pid, gid=gid, prefab=os.path.splitext(os.path.basename(rel))[0],
                              name=name, layer=layer, tag=gb["m_TagString"],
                              world=tw[comps["Transform"][0]][0], scale=tw[comps["Transform"][0]][1],
                              comps=comps, mods=mods)
        self._inst[pid] = dict(tworld=tw, nodes=nodes)
        return self._inst[pid]

    def native_nodes(self):
        out = []
        for gid, (_, n, b) in self.d.items():
            if n != "GameObject" or "m_Name" not in b:
                continue
            comps = {self.d[c["component"]["fileID"]][1]: (c["component"]["fileID"], self.d[c["component"]["fileID"]][2])
                     for c in b["m_Component"]}
            w, s = self.tworld(comps["Transform"][0])
            out.append(dict(pid=None, gid=gid, prefab=None, name=b["m_Name"], layer=b["m_Layer"],
                            tag=b["m_TagString"], world=w, scale=s, comps=comps, mods={}))
        return out

    def prefab_nodes(self):
        out = []
        for pid, (_, n, _) in self.d.items():
            if n == "Prefab":
                out += list(self.instance(pid)["nodes"].values())
        return out

    def field(self, node, comp, key):
        """Valor de um campo de script, já considerando a modificação feita na cena."""
        cid, body = node["comps"][comp]
        return node["mods"].get(cid, {}).get(key, body.get(key))


# ------------------------------------------------------------------ montagem do nível
def rnd(v, n=4):
    return round(float(v), n)


def sprite_info(node):
    sr = node["comps"].get("SpriteRenderer")
    if not sr:
        return None
    b = sr[1]
    sid = b["m_SortingLayerID"]
    return dict(sprite=sprite_name(b["m_Sprite"]),
                sort=SORTING_ORDER.get(sid, DEFAULT_SORT),
                order=b["m_SortingOrder"],
                flip_x=bool(b.get("m_FlipX", 0)))


def export_level(name, out_dir):
    sc = Scene(name)
    nodes = sc.native_nodes() + sc.prefab_nodes()
    by_pid_gid = {(n["pid"], n["gid"]): n for n in nodes if n["pid"]}

    level = dict(name=name, camera={}, player=None, goal=None, tiles=[], platforms=[], moving_platforms=[],
                 enemies=[], coins=[], kill_zones=[], decor=[])

    # --- câmeras
    cams = [(n, n["comps"]["Camera"][1]) for n in nodes if "Camera" in n["comps"]]
    for n, cb in cams:
        bg = cb["m_BackGroundColor"]
        info = dict(x=rnd(n["world"][0]), y=rnd(n["world"][1]), ortho=cb["orthographic size"],
                    color=[round(bg[c] * 255) for c in "rgb"], mask=cb["m_CullingMask"]["m_Bits"])
        if "MonoBehaviour" in n["comps"]:        # tem o Camera2DFollow -> câmera principal
            level["camera"] = info
        else:                                      # câmera de fundo, fixa na tela
            level["background_camera"] = info

    # --- PlatformMover (plataforma móvel): qual GameObject da cena é a "platform" e quais waypoints
    mover = None
    for n in nodes:
        if "MonoBehaviour" in n["comps"] and "myWaypoints" in n["comps"]["MonoBehaviour"][1] \
                and "platform" in n["comps"]["MonoBehaviour"][1]:
            mover = n["comps"]["MonoBehaviour"][1]
    moving_pid = None
    if mover:
        moving_pid = sc.stripped_go[mover["platform"]["fileID"]][0]

    for n in nodes:
        px, py, pz = n["world"]
        base = dict(x=rnd(px), y=rnd(py), z=rnd(pz))
        pf = n["prefab"]
        nm = n["name"]
        si = sprite_info(n)

        if pf == "Sparty" and nm == "Sparty":
            level["player"] = dict(x=rnd(px), y=rnd(py))
        elif pf == "Victory":
            level["goal"] = dict(x=rnd(px), y=rnd(py), radius=rnd(n["comps"]["CircleCollider2D"][1]["m_Radius"]))
        elif pf == "Coin":
            level["coins"].append(dict(x=rnd(px), y=rnd(py),
                                       value=int(sc.field(n, "MonoBehaviour", "coinValue"))))
        elif pf == "Dirt_Lava_1":
            box = n["comps"]["BoxCollider2D"][1]
            level["decor"].append(dict(base, sprite="Dirt_Lava", anim="lava", scale=[rnd(n["scale"][0]), rnd(n["scale"][1])],
                                       sort=DEFAULT_SORT, order=0))
        elif pf and pf.startswith("Dirt_"):
            level["tiles"].append(dict(base, sprite=si["sprite"], sort=si["sort"], order=si["order"]))
        elif pf == "Platform":
            sr = n["comps"]["SpriteRenderer"][1]
            box = n["comps"]["BoxCollider2D"][1]
            ent = dict(base, sprite=si["sprite"], sort=si["sort"], order=si["order"],
                       box=dict(w=rnd(box["m_Size"]["x"]), h=rnd(box["m_Size"]["y"]),
                                ox=rnd(box["m_Offset"]["x"]), oy=rnd(box["m_Offset"]["y"])))
            if n["pid"] == moving_pid:
                wps = [by_pid_gid.get((None, w["fileID"])) or next(m for m in nodes if m["gid"] == w["fileID"])
                       for w in mover["myWaypoints"]]
                ent.update(waypoints=[[rnd(w["world"][0]), rnd(w["world"][1])] for w in wps],
                           speed=float(mover["moveSpeed"]), wait=float(mover["waitAtWaypointTime"]),
                           loop=bool(mover["loop"]))
                level["moving_platforms"].append(ent)
            else:
                level["platforms"].append(ent)
        elif pf in ("Enemy", "MovingEnemy") and nm == "Enemy":
            wps = [by_pid_gid[(n["pid"], w["fileID"])] for w in sc.field(n, "MonoBehaviour", "myWaypoints")]
            level["enemies"].append(dict(
                base, sprite=si["sprite"], sort=si["sort"], order=si["order"],
                speed=float(sc.field(n, "MonoBehaviour", "moveSpeed")),
                wait=float(sc.field(n, "MonoBehaviour", "waitAtWaypointTime")),
                stun_time=float(sc.field(n, "MonoBehaviour", "stunnedTime")),
                loop=bool(sc.field(n, "MonoBehaviour", "loopWaypoints")),
                waypoints=[[rnd(w["world"][0]), rnd(w["world"][1])] for w in wps]))
        elif pf == "Tree":
            level["decor"].append(dict(base, sprite=si["sprite"], sort=si["sort"], order=si["order"],
                                       scale=[rnd(n["scale"][0]), rnd(n["scale"][1])]))
        elif pf is None and si and si["sprite"]:       # nuvens, montanhas...
            level["decor"].append(dict(base, sprite=si["sprite"], sort=si["sort"], order=si["order"],
                                       layer=n["layer"], scale=[rnd(n["scale"][0]), rnd(n["scale"][1])]))
        elif pf is None and "MonoBehaviour" in n["comps"] and nm.startswith("DeathZone"):
            b = n["comps"]["BoxCollider2D"][1]
            level["kill_zones"].append(dict(
                x=rnd(px + b["m_Offset"]["x"] * n["scale"][0]), y=rnd(py + b["m_Offset"]["y"] * n["scale"][1]),
                w=rnd(b["m_Size"]["x"] * n["scale"][0]), h=rnd(b["m_Size"]["y"] * n["scale"][1])))

    # ordem estável para facilitar diffs
    for key in ("tiles", "platforms", "enemies", "coins", "decor", "kill_zones"):
        level[key].sort(key=lambda e: (e["x"], e["y"]))
    path = os.path.join(out_dir, name.lower().replace(" ", "_") + ".json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(level, f, indent=1, ensure_ascii=False)
    return level


def main():
    for sub in ("sprites", "audio", "fonts", "levels"):
        os.makedirs(os.path.join(OUT, "assets", sub), exist_ok=True)
    spr_dir = os.path.join(OUT, "assets", "sprites")

    # 1) sprites usados no jogo (ignora ícones, botões, cachoeira... que não aparecem nas fases)
    used = ["Background/Clouds", "Background/Mountains", "Enemy/*", "Ground/*", "Lava/*", "Objects/*",
            "Player/*", "IconAndSplash/SpartyIconNoBackground"]
    ppu = {}
    exported = []
    for pat in used:
        for f in sorted(glob.glob(os.path.join(ASSETS, "Art", pat + ".*"))):
            if f.endswith((".psd", ".png")):
                rel = os.path.relpath(f, ROOT)
                if f.endswith(".png"):
                    shutil.copy(f, spr_dir)
                    ppu[os.path.splitext(os.path.basename(f))[0]] = 100
                else:
                    exported += export_sprite(rel, spr_dir, ppu)
    # Clouds.psd/Mountains.psd são imagens com várias nuvens/montanhas lado a lado; o Unity
    # as fatiou na própria cena através do tamanho do sprite. Mantemos a imagem inteira.
    with open(os.path.join(OUT, "assets", "sprites", "_ppu.json"), "w") as f:
        json.dump(ppu, f, indent=1, sort_keys=True)

    # 2) áudio e fonte
    for f in glob.glob(os.path.join(ASSETS, "Audio", "*")):
        if not f.endswith(".meta"):
            shutil.copy(f, os.path.join(OUT, "assets", "audio"))
    for f in glob.glob(os.path.join(ASSETS, "Fonts", "*")):
        if not f.endswith(".meta"):
            shutil.copy(f, os.path.join(OUT, "assets", "fonts"))

    # 3) níveis
    for name in ("Level 1", "Level 2"):
        lv = export_level(name, os.path.join(OUT, "assets", "levels"))
        print(f"{name}: {len(lv['tiles'])} tiles, {len(lv['platforms'])} plataformas, "
              f"{len(lv['moving_platforms'])} móveis, {len(lv['enemies'])} inimigos, "
              f"{len(lv['coins'])} moedas, {len(lv['kill_zones'])} zonas de morte, {len(lv['decor'])} decorações")
    print(f"{len(exported)} sprites exportados -> {spr_dir}")


if __name__ == "__main__":
    sys.exit(main())
