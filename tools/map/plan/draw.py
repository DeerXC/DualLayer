"""Pictures of a plan of platforms, for the checks of the plan (docs/DESIGN.md 7.10): the plan in A and in B, and sections across it."""
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import Normalize
from matplotlib.lines import Line2D
from matplotlib.patches import Patch, PathPatch
from matplotlib.path import Path
from shapely.geometry import LineString

from . import checks

CMAP = plt.get_cmap('YlOrBr')
NORM = Normalize(-1, 16)
MOMENT_EDGE = {'A': '#e07b00', 'B': '#2f6fd6'}
FIND_COLOUR = dict(view='#ffd400', story='#9b6bd6', clue='#e0245e', reward='#ff7ab6', act='#18a058', person='#00a3c4', mark='#7a7a7a', way='#ffffff',
                   landmark='#333333', favour='#7bd35b')
EDGE_MARK = dict(step=('o', '#ffffff'), door=('s', '#ffffff'), stair=('P', '#dddddd'), ladder=('|', '#c56a1b'), climb=('^', '#18a058'),
                 drop=('v', '#e0245e'), plank=('_', '#c56a1b'))


def poly_patch(geom, **kw):
    """A patch of a polygon or a multipolygon, with its holes."""
    verts, codes = [], []
    for g in getattr(geom, 'geoms', [geom]):
        for ring in [g.exterior] + list(g.interiors):
            xy = np.asarray(ring.coords)
            verts += list(xy); codes += [Path.MOVETO] + [Path.LINETO] * (len(xy) - 2) + [Path.CLOSEPOLY]
    return PathPatch(Path(verts, codes), **kw)


def panel(ax, plan, moment, flags):
    by = plan.by_id()
    for p in sorted(plan.platforms, key=lambda q: q.z_range()[1]):
        here = p.exists(moment, flags)
        zmid = sum(p.z_range()) / 2
        if not here:
            ax.add_patch(poly_patch(p.poly, fc='none', ec='#b8b8b8', lw=0.6, ls=(0, (2, 2)), zorder=1))
            continue
        one = p.moments != 'AB' or p.after or p.held
        ax.add_patch(poly_patch(p.poly, fc=CMAP(NORM(zmid)), ec='#3b2a22', lw=0.7, zorder=2,
                                hatch='////' if one else None, alpha=0.95))
        if one:
            ax.add_patch(poly_patch(p.poly, fc='none', ec=MOMENT_EDGE[moment], lw=1.8, zorder=3, ls='--' if (p.after or p.held) else '-'))
    cs, _ = checks.contacts(plan)
    for a, b, kind, pt, mm in cs:
        if moment in mm and by[a].exists(moment, flags) and by[b].exists(moment, flags):
            m, c = EDGE_MARK[kind]
            ax.plot(*pt, marker=m, color=c, mec='#222', ms=6 if kind != 'step' else 4, zorder=6)
    for e in plan.edges:
        if e.kind == 'wall' or moment not in e.moments or not (by[e.a].exists(moment, flags) and by[e.b].exists(moment, flags)):
            continue
        m, c = EDGE_MARK.get(e.kind, ('*', '#fff'))
        ax.plot(*e.at, marker=m, color=c, mec='#222', ms=8, mew=1.5 if e.kind == 'ladder' else 0.8, zorder=7)
    for f in plan.points:
        if moment in f.moments:
            ax.plot(*f.xy, marker='o', ms=6.5, color=FIND_COLOUR[f.kind], mec='#111', mew=0.6, zorder=8)
    for name, x, y in LABELS:
        ax.text(x, y, name, fontsize=7.5, ha='center', va='center', zorder=9, color='#111',
                bbox=dict(boxstyle='round,pad=0.15', fc='#fffaf0', ec='none', alpha=0.8))
    ax.set_aspect('equal'); ax.set_xlim(-32, 57); ax.set_ylim(-47, 9.5)
    ax.set_xticks(range(-30, 60, 10)); ax.set_yticks(range(-40, 10, 10)); ax.tick_params(labelsize=7); ax.grid(alpha=0.15)
    ax.set_facecolor('#cfe3ea')


LABELS = [('quay', 14, -24.5), ('pier', 6.4, -33), ('gangway', 46.2, -33.0), ('mole', 20, -46.6), ('heap', -7.5, -27.8), ('gate', -27, -33), ('hut', -27, -23), ('office', 1.6, -15.4),
          ('corner house', -4.95, -13.5), ('roof', 20.4, -11.0), ('sheds', 31.5, -14.0), ('loft', 25.8, -14.8), ('crates', 24.6, -23.0), ('east shed', 36.2, -17.0), ('lane', -9, -8.2),
          ('square', 6.5, -4.3), ('hall', 15, -0.3), ('hall lane', 22, 8.6), ('stall stair', 27.8, 0.4), ('orchard', 39.8, -2.4), ('rocks', 56.5, -14), ('slip', 41.7, -33.6),
          ('fallen house', 0.0, -5.2)]


def plan_picture(plan, path):
    _, flags = checks.reach(plan)
    fig, axs = plt.subplots(2, 1, figsize=(17, 20.5), dpi=100)
    for ax, m, title in ((axs[0], 'A', 'A: the evening of the fair'), (axs[1], 'B', 'B: twelve years on (dashed: a floor that an act or the lantern makes)')):
        panel(ax, plan, m, flags)
        ax.set_title(title, fontsize=14)
    leg = [Patch(fc=CMAP(NORM(z)), ec='#3b2a22', label=f'floor at {z:g} m') for z in (1, 5, 8, 11, 15)]
    leg += [Patch(fc='white', ec=MOMENT_EDGE['A'], hatch='////', lw=1.8, label='a floor of A only'),
            Patch(fc='white', ec=MOMENT_EDGE['B'], hatch='////', lw=1.8, label='a floor of B only'),
            Patch(fc='none', ec='#b8b8b8', ls='--', label='a floor of the other moment')]
    leg += [Line2D([0], [0], marker=m, color='w', mfc=c, mec='#222', ms=8, label=k) for k, (m, c) in EDGE_MARK.items()]
    leg += [Line2D([0], [0], marker='o', color='w', mfc=c, mec='#111', ms=8, label='find: ' + k) for k, c in FIND_COLOUR.items()]
    fig.legend(handles=leg, loc='lower center', ncol=7, fontsize=9, frameon=False)
    fig.suptitle('DualLayer map v5 (proposal): the harbour and the market as platforms', fontsize=15)
    fig.tight_layout(rect=(0, 0.05, 1, 0.98))
    fig.savefig(path); plt.close(fig)


CUTS = [(-5.0, 'x = -5: the mole, the quay at the heap, the corner house (its rubble in B) and its roof, the lane, the west steps, the hall lane'),
        (0.0, 'x = 0: the mole, the quay, the harbour office (two floors; the stone of B at its foot), the lane, the fallen house of the market (B), the hall lane'),
        (15.0, 'x = 15: the mole, the quay, the sea stair, the square, the hall and its loggia over the square, the hall lane'),
        (25.5, 'x = 25.5: the mole, the quay, the shed roofs and the net loft, the lane, the square, the hall lane'),
        (41.0, 'x = 41: the mole, the slip, the quay, the east stair, the lane, the orchard terraces')]


def section_picture(plan, path):
    _, flags = checks.reach(plan)
    fig, axs = plt.subplots(len(CUTS), 1, figsize=(15, 4.2 * len(CUTS)), dpi=100)
    for ax, (x, title) in zip(axs, CUTS):
        cut = LineString([(x, -60), (x, 20)])
        ax.axhspan(-3, 0, color='#cfe3ea', zorder=0)
        for moment, dz, lw in (('A', 0.08, 5), ('B', -0.08, 3)):
            for p in plan.platforms:
                if not p.exists(moment, flags):
                    continue
                inter = p.poly.intersection(cut)
                for seg in getattr(inter, 'geoms', [inter]):
                    if seg.is_empty or seg.length < 0.05 or seg.geom_type != 'LineString':
                        continue
                    ys = np.linspace(seg.coords[0][1], seg.coords[-1][1], 12)
                    zs = [p.z_at(x, y) + dz for y in ys]
                    ax.plot(ys, zs, color=MOMENT_EDGE[moment], lw=lw, alpha=0.75 if moment == 'A' else 1.0, solid_capstyle='butt')
                    if moment == 'A' or p.moments == 'B':
                        ax.text(float(np.mean(ys)), max(zs) + 0.55, p.id, fontsize=7, ha='center', color='#222')
        ax.set_title(title, fontsize=10, loc='left')
        ax.set_xlim(-48, 9); ax.set_ylim(-3, 18); ax.set_xlabel('y (m, south to north)', fontsize=8); ax.set_ylabel('height (m)', fontsize=8)
        ax.grid(alpha=0.2); ax.tick_params(labelsize=7)
    leg = [Line2D([0], [0], color=MOMENT_EDGE['A'], lw=5, label='A'), Line2D([0], [0], color=MOMENT_EDGE['B'], lw=3, label='B')]
    fig.legend(handles=leg, loc='upper right', fontsize=10)
    fig.tight_layout()
    fig.savefig(path); plt.close(fig)
