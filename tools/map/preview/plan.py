"""The plan as a picture: the net of ways over the ground."""
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import LightSource, LinearSegmentedColormap
from matplotlib.patches import Polygon as MPoly

from island import terrain as T, spec, net
from island.geo import spline

CM = LinearSegmentedColormap.from_list('isl', ['#2d6f8f', '#7fb9b4', '#e9dcae', '#c9c58a', '#a8ad78', '#b69a78', '#d8c3a5', '#f3ead9'])
KIND_COLOUR = dict(house='#e0a46c', office='#e9c35f', shed='#8b6a56', hall='#d2663f', church='#b98ad6', tower='#8a5aa8', warehouse='#cc8d5c', hut='#8fc7df', cottage='#e8e29a')
WIDTH = dict(street=2.8, ramp=2.8, path=1.7, shore=1.7, stair=2.2)


def base(ax, t, blds):
    H = t['Hc']
    rgb = LightSource(azdeg=290, altdeg=32).shade(np.where(H > 0, H, -4), cmap=CM, vert_exag=2.2, blend_mode='soft', vmin=-4, vmax=40)
    ax.imshow(rgb, extent=(T.X0 - .25, T.X1 + .25, T.Y0 - .25, T.Y1 + .25), origin='lower', interpolation='bilinear')
    ax.contour(T.GX, T.GY, np.where(H > 0, H, np.nan), levels=np.arange(4, 40, 4), colors='#5b4636', linewidths=0.3, alpha=.5)
    for b in blds:
        ax.add_patch(MPoly(np.array(b['poly'].exterior.coords), closed=True, fc=KIND_COLOUR.get(b['kind'], '#ddd'), ec='#3b2a22', lw=0.6, alpha=.92, zorder=3))
    mol = spline(spec.MOLE, 80)
    ax.plot(mol[:, 0], mol[:, 1], color='#4a3a2e', lw=6, solid_capstyle='round', zorder=2)
    ax.plot(mol[:, 0], mol[:, 1], color='#d9c8a8', lw=4.2, solid_capstyle='round', zorder=2)
    ax.set_aspect('equal'); ax.set_xlim(-76, 70); ax.set_ylim(-52, 58); ax.set_xticks([]); ax.set_yticks([])


def draw_ways(ax, t):
    for w in t['ways']:
        p = w['p']
        if w.get('closed'):
            ax.plot(p[:, 0], p[:, 1], color='#999', lw=1.0, alpha=.35, zorder=4); continue
        ax.plot(p[:, 0], p[:, 1], color='#3a2c22', lw=WIDTH[w['kind']] + 1.5, solid_capstyle='round', zorder=4)
        ax.plot(p[:, 0], p[:, 1], color='#fffaf0', lw=WIDTH[w['kind']], solid_capstyle='round', zorder=5)


def draw(t, blds, out_path):
    """net.png: what is walked (a closed way faint); stars are overlooks, diamonds dead ends, the cross the start."""
    r = net.analyse(t)
    fig, ax = plt.subplots(1, 1, figsize=(10, 8.4), dpi=90)
    base(ax, t, blds); draw_ways(ax, t)
    for n, _ in r['dead']:
        x, y = r['pos'][n][:2]; ax.scatter([x], [y], marker='D', s=55, fc='#7ad07a', ec='#1d3b1d', lw=1, zorder=9)
    for o in t['overlooks'].values():
        ax.scatter([o['xy'][0]], [o['xy'][1]], marker='*', s=230, fc='#ffe14a', ec='#6a4a00', lw=1, zorder=10)
    sx, sy = r['pos'][r['start']][:2]; ax.scatter([sx], [sy], marker='P', s=120, fc='#ff5a5a', ec='k', zorder=11)
    fig.tight_layout(); fig.savefig(out_path, bbox_inches='tight'); plt.close(fig)
