#!/usr/bin/env python3
"""Ordena encapsulados ya publicados de decretos sin alterar sus textos ni destinos."""
from __future__ import annotations

import argparse
import re
from pathlib import Path

OPEN = '<div class="leydo-doclist">\n'
CARD = re.compile(r'<a class="leydo-doc" href="decreto-(\d+)-(\d{4})/">[\s\S]*?</a>')


def reorder(text: str, year: int) -> tuple[str, int]:
    if text.count(OPEN) != 1:
        raise ValueError(f'Portada {year}: lista duplicada o ausente')
    before, rest = text.split(OPEN, 1)
    if '</div>' not in rest:
        raise ValueError(f'Portada {year}: cierre de lista ausente')
    body, after = rest.split('</div>', 1)
    matches = list(CARD.finditer(body))
    if not matches or re.sub(CARD, '', body).strip():
        raise ValueError(f'Portada {year}: contenido ajeno dentro de la lista')
    numbers = [int(match[1]) for match in matches]
    if len(set(numbers)) != len(numbers) or any(int(match[2]) != year for match in matches):
        raise ValueError(f'Portada {year}: número o año duplicado/inválido')
    expected = re.search(r'<strong>(\d+)</strong> decretos', before)
    if expected is None or int(expected[1]) != len(numbers):
        raise ValueError(f'Portada {year}: conteo distinto a encapsulados')
    if numbers not in (sorted(numbers), sorted(numbers, reverse=True)):
        raise ValueError(f'Portada {year}: orden mixto requiere revisión manual')
    cards = {int(m[1]): m[0] for m in matches}
    ordered = '\n'.join(cards[n] for n in sorted(numbers, reverse=True))
    return before + OPEN + ordered + '\n</div>' + after, len(cards)


def main(argv=None) -> int:
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--repo',type=Path,default=Path.cwd())
    parser.add_argument('--inicio',type=int,default=2016)
    parser.add_argument('--fin',type=int,default=2025)
    args=parser.parse_args(argv)
    staged=[]
    for year in range(args.inicio,args.fin+1):
        path=args.repo/f'docs/decretos/{year}/index.md'
        before=path.read_text(encoding='utf-8')
        after,count=reorder(before,year)
        staged.append((path,before,after,count))
    # Valida todas las portadas antes de modificar la primera.
    for path,before,after,count in staged:
        if before!=after:
            path.write_text(after,encoding='utf-8',newline='\n')
        print(f'{path.parent.name}: {count} tarjetas; cambio={before!=after}')
    return 0


if __name__=='__main__':
    raise SystemExit(main())
