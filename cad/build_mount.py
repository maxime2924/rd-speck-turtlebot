"""Plaque de fixation Speck -> TurtleBot3 Burger (v1, 30 novembre 2026).
Usage : python3 build_mount.py sortie.stl   (ecrit aussi sortie_impression.stl)
Repere robot : x = avant, y = gauche, z = haut (z = 0 : dessous de la plaque du bas).
Cotes en mm. Les valeurs marquees (?) sont estimees sur photos et absorbees par des fentes."""
import sys
import numpy as np
import trimesh
from shapely.geometry import box, Point, Polygon
from shapely.ops import unary_union

OUT = sys.argv[1]

# ---- Robot (modele ROBOTIS, confirme par photos le 30/11) ----
EAR_X = 64.0        # x des trous d'oreille au bord avant
EAR_Y = 12.0        # oreilles INTERIEURES (libres), 24 mm entre elles ; les exterieures (48 mm) portent les entretoises
P4_TOP = 141.5      # dessus de la plaque du haut (oreilles)
P1_TOP = 9.0        # dessus de la plaque du bas (oreilles) ; ecart P1-P4 = 132,5 (pas des plaques)
EAR_TIP_X = 68.8    # bout des oreilles

# ---- Speck (photos, +/- 3 mm) ----
SW, SL = 76.0, 126.0          # cadre (y, z), pattes comprises
POST_DY, POST_DZ = 60.6, 101.6  # colonnes de coin (?)
POST_TOP_INSET = 8.0           # colonne haute sous le bord cote lentille (?)

# ---- Plaque ----
T = 4.0
X_BACK = 74.0                  # face cote robot (5 mm devant les oreilles)
X_FRONT = X_BACK + T           # face contre la Speck
Z_TOP = P4_TOP                 # haut de la Speck a fleur du dessus de la plaque du haut
Z_BOT = Z_TOP - SL             # bas des pattes de la Speck (15,5)
HOOK_T, HOOK_W = 4.0, 13.0
HOOK_X0 = 59.0                 # bout arriere des crochets
HOOK_SLOT = 5.0                # fente en x autour de EAR_X
HOLE = 3.4                     # passage M3
CB_D, CB_DEPTH = 6.6, 2.4      # lamage des vis de coin (face cote robot)
POCKET = 0.0                   # pas de creux (face avant a plat sur le plateau) ; si la carte touche : rondelles sur les vis de coin

def prism(poly, w0, w1, axis):
    m = trimesh.creation.extrude_polygon(poly, height=w1 - w0)
    m.apply_translation([0, 0, w0])
    M = {'z': np.eye(4),
         'x': np.array([[0,0,1,0],[1,0,0,0],[0,1,0,0],[0,0,0,1]], float),   # (u,v,w)=(y,z,x)
         'y': np.array([[1,0,0,0],[0,0,1,0],[0,1,0,0],[0,0,0,1]], float)}[axis]  # (u,v,w)=(x,z,y)
    m.apply_transform(M)
    return m

def rrect(a0, a1, b0, b1, r):
    return box(a0 + r, b0 + r, a1 - r, b1 - r).buffer(r, 16)

def slot2d(c, L, d, along):
    (u, v) = c
    if along == 'u':
        p0, p1, rect = (u - L/2, v), (u + L/2, v), box(u - L/2, v - d/2, u + L/2, v + d/2)
    else:
        p0, p1, rect = (u, v - L/2), (u, v + L/2), box(u - d/2, v - L/2, u + d/2, v + L/2)
    return unary_union([Point(p0).buffer(d/2, 24), Point(p1).buffer(d/2, 24), rect])

U = lambda ms: trimesh.boolean.union(ms, engine='manifold')
D = lambda a, bs: trimesh.boolean.difference([a] + bs, engine='manifold')

# --- plaque (y,z) : corps + pieds jusqu'au crochet bas ---
body = rrect(-SW/2, SW/2, Z_BOT, Z_TOP, 4.0)
feet = [rrect(s*EAR_Y - HOOK_W/2, s*EAR_Y + HOOK_W/2, P1_TOP, Z_BOT + 8, 1.5) for s in (-1, 1)]
risers = [box(s*EAR_Y - HOOK_W/2, Z_TOP - 2, s*EAR_Y + HOOK_W/2, Z_TOP + HOOK_T) for s in (-1, 1)]
parts = [prism(unary_union([body] + feet + risers), X_BACK, X_FRONT, 'x')]

for s in (-1, 1):
    y0, y1 = s*EAR_Y - HOOK_W/2, s*EAR_Y + HOOK_W/2
    # crochet haut : pose SUR l'oreille de la plaque du haut
    parts.append(prism(box(HOOK_X0, y0, X_BACK + 1, y1), Z_TOP, Z_TOP + HOOK_T, 'z'))
    g = Polygon([(70.0, 0), (X_BACK + 1, 0), (X_BACK + 1, -8)])          # gousset sous le crochet, devant l'oreille
    gm = prism(g, y0 + 2, y1 - 2, 'y'); gm.apply_translation([0, 0, Z_TOP]); parts.append(gm)
    # crochet bas : pose SUR l'oreille de la plaque du bas
    parts.append(prism(box(HOOK_X0, y0, X_BACK + 1, y1), P1_TOP, P1_TOP + HOOK_T, 'z'))
    g = Polygon([(70.0, 0), (X_BACK + 1, 0), (X_BACK + 1, 8)])           # gousset au-dessus du crochet
    gm = prism(g, y0 + 2, y1 - 2, 'y'); gm.apply_translation([0, 0, P1_TOP + HOOK_T]); parts.append(gm)

solid = U(parts)

cuts = []
for s in (-1, 1):
    for z0 in (Z_TOP, P1_TOP):
        cuts.append(prism(slot2d((EAR_X, s*EAR_Y), HOOK_SLOT, HOLE, 'u'), z0 - 1, z0 + HOOK_T + 1, 'z'))
post_z = [Z_TOP - POST_TOP_INSET, Z_TOP - POST_TOP_INSET - POST_DZ]
pads = []
for sy in (-1, 1):
    for pz in post_z:
        y = sy * POST_DY / 2
        cuts.append(prism(slot2d((y, pz), 6.0, HOLE, 'v'), X_BACK - 1, X_FRONT + 1, 'x'))
        cuts.append(prism(slot2d((y, pz), 6.0, CB_D, 'v'), X_BACK - 1, X_BACK + CB_DEPTH, 'x'))
        pads.append(Point(y, pz).buffer(7.0, 24))
# degagement de 1,5 mm sur la face avant (sous la carte), sauf bord de 4 mm et autour des colonnes
pocket = rrect(-SW/2 + 4, SW/2 - 4, Z_BOT + 4, Z_TOP - 4, 2.0).difference(unary_union(pads))
if POCKET > 0:
    cuts.append(prism(pocket, X_FRONT - POCKET, X_FRONT + 1, 'x'))

final = D(solid, cuts)
final.merge_vertices()
print('watertight', final.is_watertight, 'volume_cm3', round(final.volume/1000, 1), 'bounds', final.bounds.round(1).tolist())
final.export(OUT)

Tp = np.array([[0,1,0,0],[0,0,1,0],[-1,0,0,X_FRONT],[0,0,0,1]], float)   # face avant sur le plateau
pm = final.copy(); pm.apply_transform(Tp); pm.apply_translation(-pm.bounds[0])
pm.export(OUT.replace('.stl', '_impression.stl'))
print('impression', pm.bounds.round(1).tolist(), pm.is_watertight)
