"""Draw every four-week Brent estimate in the six-market sample."""
from pathlib import Path
import sys
import matplotlib.pyplot as plt

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from geoscope import ROOT, rows


def plot():
    """Place the March extremes in the context of all available Fridays."""
    sample = rows('weekly', panel='Six', horizon=4)
    values = [r['net'] for r in sample]
    fig, ax = plt.subplots(figsize=(10, 4.25))
    fig.subplots_adjust(left=.06, right=.97, top=.83, bottom=.12)
    ink, green, clay = '#163747', '#00766a', '#ae4026'
    ax.axvspan(8.5, 12.5, color='#fdf1e9')
    ax.plot(values, color=green, lw=2.2, marker='o', ms=5, zorder=3)
    for i, dx, dy in [(8,-34,-27),(9,-44,13),(10,10,-24),(12,47,6),(25,-24,17)]:
        r = sample[i]
        label = r['end'][-2:].lstrip('0')+' '+{'02':'Feb','03':'Mar','06':'Jun'}[r['end'][5:7]]
        ax.scatter(i,values[i],s=62, color=clay, edgecolors='white',zorder=4)
        ax.annotate(f"{label}  {values[i]:.2f}", (i,values[i]), xytext=(dx,dy),
                    textcoords='offset points', ha='center', weight='bold', color=ink,
                    fontsize=10, arrowprops=dict(arrowstyle='-',color=clay))
    ax.set(xlim=(-.4,25.4),ylim=(0,21),yticks=range(0,21,5))
    ax.set_xticks([0,5,9,13,17,22], ['Jan','Feb','Mar','Apr','May','Jun'])
    ax.tick_params(colors=ink,length=0,pad=7,labelsize=11)
    ax.spines[:].set_visible(False)
    ax.grid(axis='y', color='#dce5e6')
    fig.text(.055,.91,'Brent’s net score on each Friday, January to June 2026',weight='bold',size=16,color=ink)
    fig.text(.055,.848,'Points   /   Six markets   /   Four-week forecast horizon',size=11,color=green)
    fig.savefig(ROOT / 'figures/weekly.png',dpi=190)
    plt.close(fig)


if __name__ == '__main__':
    plot()
