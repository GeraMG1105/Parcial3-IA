"""
DIJKSTRA - MAPA DE CIUDADES DE MÉXICO
=======================================
Grafo de 11 ciudades con distancias reales
aproximadas por carretera (en kilómetros).
"""

import heapq
import os
import glob
import networkx as nx
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from PIL import Image

# ─────────────────────────────────────────
#  SECCIÓN 1: GRAFO DE CIUDADES
# ─────────────────────────────────────────

ARISTAS = [
    ('CDMX',       'Puebla',       130),
    ('CDMX',       'Toluca',        65),
    ('CDMX',       'Querétaro',    220),
    ('Querétaro',  'Guadalajara',  260),
    ('Querétaro',  'SLP',          210),
    ('Guadalajara','Tepic',        175),
    ('Guadalajara','Colima',       195),
    ('Guadalajara','Morelia',      165),
    ('Toluca',     'Morelia',      145),
    ('Morelia',    'Colima',       190),
    ('Puebla',     'Oaxaca',       340),
    ('Puebla',     'Veracruz',     300),
    ('SLP',        'Monterrey',    430),
]

ORIGEN  = 'Tepic'
DESTINO = 'CDMX'   # Camino final que se resaltará

OUT_DIR = "pasos_mexico"
os.makedirs(OUT_DIR, exist_ok=True)

# ─────────────────────────────────────────
#  SECCIÓN 2: CONSTRUIR GRAFO (networkx)
# ─────────────────────────────────────────

G = nx.Graph()
G.add_weighted_edges_from(ARISTAS)

# Posiciones manuales para reflejar geografía aproximada
POS = {
    'Monterrey':   (4.5, 4.5),
    'SLP':         (3.2, 3.5),
    'Tepic':       (1.0, 3.3),
    'Querétaro':   (3.2, 2.8),
    'Guadalajara': (1.8, 2.5),
    'Colima':      (1.5, 1.6),
    'Morelia':     (2.5, 1.8),
    'Toluca':      (3.0, 2.0),
    'CDMX':        (3.8, 1.9),
    'Puebla':      (4.5, 1.8),
    'Veracruz':    (5.5, 2.1),
    'Oaxaca':      (4.5, 0.9),
}

PESOS_LABEL = {(u, v): f"{d['weight']} km"
               for u, v, d in G.edges(data=True)}

# ─────────────────────────────────────────
#  SECCIÓN 3: FUNCIÓN DE DIBUJO
# ─────────────────────────────────────────

COLOR = {
    'normal':   '#546E7A',
    'activo':   '#FF7043',
    'visitado': '#42A5F5',
    'camino':   '#66BB6A',
    'origen':   '#FFF176',
}

def dibujar(distancias, visitados, nodo_actual, camino, paso, titulo, archivo):

    fig, ax = plt.subplots(figsize=(11, 7))
    fig.patch.set_facecolor('#1A1A2E')
    ax.set_facecolor('#1A1A2E')

    # Color de cada nodo según estado
    colores_nodos = []
    for n in G.nodes():
        if n in camino and len(camino) > 1:
            colores_nodos.append(COLOR['camino'])
        elif n == ORIGEN:
            colores_nodos.append(COLOR['origen'])
        elif n == nodo_actual:
            colores_nodos.append(COLOR['activo'])
        elif n in visitados:
            colores_nodos.append(COLOR['visitado'])
        else:
            colores_nodos.append(COLOR['normal'])

    # Aristas del camino óptimo
    aristas_camino = set()
    for i in range(len(camino) - 1):
        aristas_camino.add((camino[i], camino[i+1]))
        aristas_camino.add((camino[i+1], camino[i]))

    colores_aristas = ['#66BB6A' if (u,v) in aristas_camino else '#37474F'
                       for u, v in G.edges()]
    anchos_aristas  = [3.5 if (u,v) in aristas_camino else 1.0
                       for u, v in G.edges()]

    # Dibujar grafo
    nx.draw_networkx_nodes(G, POS, node_color=colores_nodos,
                           node_size=1200, ax=ax)
    nx.draw_networkx_edges(G, POS, edge_color=colores_aristas,
                           width=anchos_aristas, ax=ax)

    # Etiqueta: nombre + distancia acumulada actual
    labels = {n: f"{n}\n{'∞' if distancias[n]==float('inf') else str(distancias[n])+' km'}"
              for n in G.nodes()}
    nx.draw_networkx_labels(G, POS, labels, font_size=7.5,
                            font_color='white', font_weight='bold', ax=ax)

    # Pesos en aristas (solo distancias, sin "km" para no saturar)
    pesos_simples = {(u,v): d['weight'] for u,v,d in G.edges(data=True)}
    nx.draw_networkx_edge_labels(G, POS, pesos_simples,
                                 font_color='#FFD54F', font_size=7, ax=ax)

    # Leyenda
    leyenda = [
        mpatches.Patch(color=COLOR['origen'],   label=f'Origen ({ORIGEN})'),
        mpatches.Patch(color=COLOR['normal'],   label='Sin visitar'),
        mpatches.Patch(color=COLOR['activo'],   label='Procesando'),
        mpatches.Patch(color=COLOR['visitado'], label='Visitado'),
        mpatches.Patch(color=COLOR['camino'],   label='Camino óptimo'),
    ]
    ax.legend(handles=leyenda, loc='lower left',
              facecolor='#0F3460', labelcolor='white', fontsize=8.5)

    ax.set_title(f"Paso {paso}: {titulo}", color='white', fontsize=12, pad=14)
    ax.axis('off')
    plt.tight_layout()
    plt.savefig(archivo, dpi=130, bbox_inches='tight',
                facecolor=fig.get_facecolor())
    plt.close()

# ─────────────────────────────────────────
#  SECCIÓN 4: DIJKSTRA CON CAPTURAS
# ─────────────────────────────────────────

def dijkstra_visual(G, origen):
    adj = {n: [] for n in G.nodes()}
    for u, v, d in G.edges(data=True):
        adj[u].append((v, d['weight']))
        adj[v].append((u, d['weight']))

    distancias = {n: float('inf') for n in G.nodes()}
    distancias[origen] = 0
    previo    = {n: None for n in G.nodes()}
    cola      = [(0, origen)]
    visitados = set()
    num_paso  = 0

    dibujar(distancias, visitados, None, [], 0,
            f"Estado inicial — origen '{origen}' = 0 km",
            f"{OUT_DIR}/paso_00.png")

    print(f"\n{'='*55}")
    print(f"  DIJKSTRA · ciudades de México · origen: {origen}")
    print(f"{'='*55}")

    while cola:
        dist_actual, nodo_actual = heapq.heappop(cola)
        if nodo_actual in visitados:
            continue
        visitados.add(nodo_actual)
        num_paso += 1

        print(f"\n  Paso {num_paso}: '{nodo_actual}'  (acumulado: {dist_actual} km)")

        for vecino, peso in adj[nodo_actual]:
            if vecino in visitados:
                continue
            nueva = dist_actual + peso
            print(f"    → {vecino}: {dist_actual}+{peso}={nueva} km  "
                  f"(antes: {distancias[vecino]})", end="")
            if nueva < distancias[vecino]:
                distancias[vecino] = nueva
                previo[vecino]     = nodo_actual
                heapq.heappush(cola, (nueva, vecino))
                print("  ✓")
            else:
                print()

        dibujar(distancias, visitados, nodo_actual, [],
                num_paso,
                f"Procesando '{nodo_actual}'  |  dist acumulada: {dist_actual} km",
                f"{OUT_DIR}/paso_{num_paso:02d}.png")

    return distancias, previo

# ─────────────────────────────────────────
#  SECCIÓN 5: RECONSTRUCCIÓN Y FRAMES FINALES
# ─────────────────────────────────────────

def reconstruir(previo, origen, destino):
    camino, n = [], destino
    while n:
        camino.append(n); n = previo[n]
    camino.reverse()
    return camino if (camino and camino[0] == origen) else []

distancias, previo = dijkstra_visual(G, ORIGEN)

print(f"\n{'='*55}")
print("  DISTANCIAS MÍNIMAS DESDE", ORIGEN)
print(f"{'='*55}")

for nodo in sorted(G.nodes()):
    cam  = reconstruir(previo, ORIGEN, nodo)
    ruta = " → ".join(cam)
    print(f"  {ORIGEN} → {nodo}: {distancias[nodo]} km   [{ruta}]")

# Frame final: camino CDMX → Monterrey resaltado
cam_final = reconstruir(previo, ORIGEN, DESTINO)
dibujar(distancias, set(G.nodes()), None, cam_final,
        99, f"Ruta óptima {ORIGEN} → {DESTINO}  ({distancias[DESTINO]} km)",
        f"{OUT_DIR}/final_{DESTINO}.png")

# ─────────────────────────────────────────
#  SECCIÓN 6: EXPORTAR GIF ANIMADO
# ─────────────────────────────────────────

def exportar_gif(frames_dir, out_path):
    pasos   = sorted(glob.glob(f"{frames_dir}/paso_*.png"))
    finales = sorted(glob.glob(f"{frames_dir}/final_*.png"))
    frames  = [Image.open(f).convert('RGB') for f in pasos + finales]
    durs    = [900] * len(pasos) + [2500] * len(finales)
    frames[0].save(out_path, save_all=True, append_images=frames[1:],
                   duration=durs, loop=0, optimize=False)
    print(f"\n  GIF guardado → {out_path}  ({os.path.getsize(out_path)//1024} KB)")

exportar_gif(OUT_DIR, "dijkstra_mexico.gif")
