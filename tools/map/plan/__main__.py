"""python tools/map/plan [check | draw] [--out DIR]: the paper gate of the proposal of map v5 (docs/DESIGN.md 14) and its pictures.

    check   the checks of the plan of the slice (the harbour and the market) and its measures; exit code 1 when one fails
    draw    the plan in A and in B and five sections, into build/plan (or --out)
"""
import argparse
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
REPO = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))

from plan import checks, draw, harbour  # noqa: E402


def run(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('cmd', choices=['check', 'draw'])
    ap.add_argument('--out', default=os.path.join(REPO, 'build', 'plan'))
    a = ap.parse_args(argv)
    plan = harbour.slice_plan()
    if a.cmd == 'check':
        results, info = checks.run(plan)
        lines, bad = checks.format_report(results)
        print('\n'.join(lines))
        for k, v in info.items():
            print(f'  measured  {k}: {v}')
        print('paper gate of the slice:', 'passed' if not bad else f'{bad} check(s) failed')
        return 1 if bad else 0
    os.makedirs(a.out, exist_ok=True)
    draw.plan_picture(plan, os.path.join(a.out, 'v5_plan.png'))
    draw.section_picture(plan, os.path.join(a.out, 'v5_sections.png'))
    print('wrote', os.path.relpath(os.path.join(a.out, 'v5_plan.png'), REPO), 'and v5_sections.png')
    return 0


if __name__ == '__main__':
    sys.exit(run())
