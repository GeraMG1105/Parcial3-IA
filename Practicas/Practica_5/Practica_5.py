"""
ÁRBOL DE EXPANSIÓN MÍNIMO Y MÁXIMO — KRUSKAL
==============================================
Kruskal construye el MST de forma global:
  1. Ordena TODAS las aristas por peso (asc o desc).
  2. Recorre la lista e intenta agregar cada arista.
  3. Solo la agrega si NO forma un ciclo (usa Union-Find).
  4. Se detiene cuando el árbol tiene (n-1) aristas.

Diferencia clave con Prim:
  - Prim crece el árbol desde un nodo raíz, vecino a vecino.
  - Kruskal no tiene raíz: trabaja con aristas sueltas
    y las une usando la estructura Union-Find para
    detectar ciclos eficientemente.
"""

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

G = nx.Graph()
G.add_weighted_edges_from(ARISTAS)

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

# ─────────────────────────────────────────
#  SECCIÓN 2: UNION-FIND (Conjuntos Disjuntos)
#
#  Estructura que responde en tiempo casi O(1):
#  "¿Están u y v en el mismo componente?"
#  Si lo están → agregar la arista formaría un ciclo → rechazar.
#  Si no lo están → agregar la arista y unir sus componentes.
# ─────────────────────────────────────────

class UnionFind:
    def __init__(self, nodos):
        # Al inicio cada nodo es su propio padre (componente de 1)
        self.padre = {n: n for n in nodos}
        self.rango  = {n: 0 for n in nodos}   # optimización de unión

    def find(self, x):
        """Encuentra la raíz del componente de x (con compresión de ruta)."""
        if self.padre[x] != x:
            self.padre[x] = self.find(self.padre[x])   # compresión
        return self.padre[x]

    def union(self, x, y):
        """Une los componentes de x e y. Retorna False si ya estaban unidos."""
        rx, ry = self.find(x), self.find(y)
        if rx == ry:
            return False   # misma raíz → ciclo
        # Unir el árbol de menor rango bajo el de mayor rango
        if self.rango[rx] < self.rango[ry]:
            rx, ry = ry, rx
        self.padre[ry] = rx
        if self.rango[rx] == self.rango[ry]:
            self.rango[rx] += 1
        return True

# ─────────────────────────────────────────
#  SECCIÓN 3: FUNCIÓN DE DIBUJO
#
#  Colores por rol de cada arista en el paso actual:
#    Verde   → ya confirmada en el MST
#    Naranja → la que se evalúa ahora (candidata)
#    Rojo    → rechazada por formar ciclo
#    Gris    → aún no evaluada
# ─────────────────────────────────────────

COLOR_NODO = {
    'normal':    '#546E7A',
    'en_arbol':  '#42A5F5',
}
COLOR_ARISTA = {
    'mst':        '#66BB6A',   # verde  → en el árbol
    'candidata':  '#FF7043',   # naranja→ evaluándose ahora
    'rechazada':  '#EF5350',   # rojo   → ciclo detectado
    'pendiente':  '#37474F',   # gris   → no evaluada aún
}

def dibujar(aristas_mst, arista_candidata, aristas_rechazadas,
            costo_total, modo, paso, titulo, archivo):
    """
    aristas_mst       : set de frozenset → confirmadas
    arista_candidata  : tuple (u,v) o None
    aristas_rechazadas: set de frozenset → rechazadas hasta ahora
    costo_total       : int
    modo              : 'min' o 'max' (cambia colores de título)
    """

    fig, ax = plt.subplots(figsize=(11, 7))
    color_fondo = '#1A1A2E'
    fig.patch.set_facecolor(color_fondo)
    ax.set_facecolor(color_fondo)

    # ── Nodos: azul si ya tienen al menos una arista MST ──
    nodos_en_arbol = set()
    for par in aristas_mst:
        nodos_en_arbol.update(par)

    colores_nodos = [
        COLOR_NODO['en_arbol'] if n in nodos_en_arbol
        else COLOR_NODO['normal']
        for n in G.nodes()
    ]

    # ── Aristas: clasificar cada una ──
    colores_aristas = []
    anchos_aristas  = []
    for u, v in G.edges():
        par = frozenset({u, v})
        if arista_candidata and frozenset(arista_candidata) == par:
            colores_aristas.append(COLOR_ARISTA['candidata'])
            anchos_aristas.append(4.5)
        elif par in aristas_mst:
            colores_aristas.append(COLOR_ARISTA['mst'])
            anchos_aristas.append(3.0)
        elif par in aristas_rechazadas:
            colores_aristas.append(COLOR_ARISTA['rechazada'])
            anchos_aristas.append(1.2)
        else:
            colores_aristas.append(COLOR_ARISTA['pendiente'])
            anchos_aristas.append(0.8)

    # ── Dibujar grafo ──
    nx.draw_networkx_nodes(G, POS, node_color=colores_nodos,
                           node_size=1200, ax=ax)
    nx.draw_networkx_edges(G, POS, edge_color=colores_aristas,
                           width=anchos_aristas, ax=ax)
    nx.draw_networkx_labels(G, POS, {n: n for n in G.nodes()},
                            font_size=8, font_color='white',
                            font_weight='bold', ax=ax)
    nx.draw_networkx_edge_labels(
        G, POS, {(u, v): d['weight'] for u, v, d in G.edges(data=True)},
        font_color='#FFD54F', font_size=7, ax=ax)

    # Costo acumulado
    color_costo = '#A5D6A7' if modo == 'min' else '#FFCC80'
    ax.text(0.98, 0.04, f"Costo acumulado: {costo_total} km",
            transform=ax.transAxes, ha='right', va='bottom',
            color=color_costo, fontsize=10, fontweight='bold',
            bbox=dict(boxstyle='round,pad=0.4', facecolor='#0F3460',
                      edgecolor=color_costo, linewidth=0.8))

    # Leyenda
    leyenda = [
        mpatches.Patch(color=COLOR_NODO['en_arbol'],    label='Nodo en árbol'),
        mpatches.Patch(color=COLOR_ARISTA['mst'],       label='Arista aceptada'),
        mpatches.Patch(color=COLOR_ARISTA['candidata'], label='Evaluando ahora'),
        mpatches.Patch(color=COLOR_ARISTA['rechazada'], label='Rechazada (ciclo)'),
        mpatches.Patch(color=COLOR_ARISTA['pendiente'], label='Pendiente'),
    ]
    ax.legend(handles=leyenda, loc='lower left',
              facecolor='#0F3460', labelcolor='white', fontsize=8)

    etiqueta = "MÍNIMO" if modo == 'min' else "MÁXIMO"
    color_titulo = '#A5D6A7' if modo == 'min' else '#FFCC80'
    ax.set_title(f"[Kruskal {etiqueta}] Paso {paso}: {titulo}",
                 color=color_titulo, fontsize=11, pad=14)
    ax.axis('off')
    plt.tight_layout()
    plt.savefig(archivo, dpi=130, bbox_inches='tight',
                facecolor=fig.get_facecolor())
    plt.close()

# ─────────────────────────────────────────
#  SECCIÓN 4: ALGORITMO DE KRUSKAL
#
#  Parámetro 'modo':
#    'min' → ordena aristas ascendente  (MST mínimo)
#    'max' → ordena aristas descendente (MST máximo)
# ─────────────────────────────────────────

def kruskal_visual(G, modo, out_dir):
    os.makedirs(out_dir, exist_ok=True)

    nodos = list(G.nodes())
    uf    = UnionFind(nodos)

    # Ordenar todas las aristas por peso
    todas = sorted(
        [(d['weight'], u, v) for u, v, d in G.edges(data=True)],
        reverse=(modo == 'max')   # ascendente=min, descendente=max
    )

    aristas_mst       = set()    # frozensets aceptados
    aristas_rechazadas = set()   # frozensets rechazados
    costo_total = 0
    num_paso    = 0
    etiqueta    = "MÍNIMO" if modo == 'min' else "MÁXIMO"

    # Frame inicial
    dibujar(aristas_mst, None, aristas_rechazadas,
            0, modo, 0,
            f"Aristas ordenadas ({etiqueta}) — listas para evaluar",
            f"{out_dir}/paso_00.png")

    print(f"\n{'='*60}")
    print(f"  KRUSKAL {etiqueta} · ciudades de México")
    print(f"  Orden de evaluación:")
    for w, u, v in todas:
        print(f"    {u} ─ {v}  ({w} km)")
    print(f"{'='*60}")

    for peso, u, v in todas:

        # ¿Ya tenemos n-1 aristas? El árbol está completo
        if len(aristas_mst) == len(nodos) - 1:
            break

        num_paso += 1
        print(f"\n  Paso {num_paso}: evaluar {u} ─ {v}  ({peso} km)", end="")

        if uf.union(u, v):
            # No forma ciclo → aceptar
            aristas_mst.add(frozenset({u, v}))
            costo_total += peso
            resultado = "✓ ACEPTADA"
            print(f"  {resultado}  | costo: {costo_total} km")
            titulo = f"Aceptar {u}─{v} ({peso} km)  | costo: {costo_total} km"
        else:
            # Forma ciclo → rechazar
            aristas_rechazadas.add(frozenset({u, v}))
            resultado = "✗ RECHAZADA (ciclo)"
            print(f"  {resultado}")
            titulo = f"Rechazar {u}─{v} ({peso} km)  — formaría ciclo"

        dibujar(aristas_mst, (u, v), aristas_rechazadas,
                costo_total, modo, num_paso, titulo,
                f"{out_dir}/paso_{num_paso:02d}.png")

    return aristas_mst, costo_total

# ─────────────────────────────────────────
#  SECCIÓN 5: EJECUTAR AMBOS MODOS
# ─────────────────────────────────────────

for modo, out_dir, gif_name in [
    ('min', 'pasos_kruskal_min', 'kruskal_minimo.gif'),
    ('max', 'pasos_kruskal_max', 'kruskal_maximo.gif'),
]:
    aristas_mst, costo = kruskal_visual(G, modo, out_dir)
    etiqueta = "MÍNIMO" if modo == 'min' else "MÁXIMO"

    print(f"\n{'='*60}")
    print(f"  MST {etiqueta} completo — costo total: {costo} km")
    print(f"{'='*60}")
    for par in aristas_mst:
        u, v = tuple(par)
        print(f"    {u} ─ {v}  ({G[u][v]['weight']} km)")

    # Frame final con el árbol completo
    dibujar(aristas_mst, None, set(),
            costo, modo, 99,
            f"MST {etiqueta} completo — {costo} km",
            f"{out_dir}/final_mst.png")

    # ─────────────────────────────────────────
    #  SECCIÓN 6: EXPORTAR GIF
    # ─────────────────────────────────────────
    pasos   = sorted(glob.glob(f"{out_dir}/paso_*.png"))
    finales = sorted(glob.glob(f"{out_dir}/final_*.png"))
    frames  = [Image.open(f).convert('RGB') for f in pasos + finales]
    durs    = [1000] * len(pasos) + [3000] * len(finales)
    gif_path = os.path.join(os.path.dirname(__file__), gif_name)
    frames[0].save(gif_path, save_all=True, append_images=frames[1:],
                   duration=durs, loop=0, optimize=False)
    print(f"\n  GIF guardado → {gif_path}  ({os.path.getsize(gif_path)//1024} KB)")