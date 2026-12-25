"""Render a founder-facing Markdown brief from a saved web_match result."""
import argparse
import html
import json
import re
import sys
from pathlib import Path
from urllib.parse import quote, urlsplit

from language import TERMS


def text(value):
    """Keep public names and labels on one line, outside Markdown syntax."""
    clean = html.escape(" ".join(value.split()), quote=False)
    return re.sub(r'([\\`*_\[\]|~])', r'\\\1', clean)


def link(company, url):
    parts = urlsplit(url)
    if (parts.scheme not in ('http', 'https') or not parts.hostname
            or parts.username is not None or parts.password is not None
            or any(c.isspace() or c in '\\<>' for c in url)):
        raise ValueError('Invalid disclosure URL')
    safe = quote(url, safe="/:?&=%#+,;@!~-._$")
    return f'[{text(company)}]({safe})'


def render(result):
    """Keep the existing shortlist order and use the disclosure for this investor."""
    zh = '产品' in result['profile']['dims']
    heading = '推荐投资机构' if zh else 'Investor shortlist'
    blocks = ['# ' + heading]
    if result.get('demo'):
        blocks.append('虚构示例' if zh else 'Fictional example')
    if not result['shortlist']:
        blocks.append('暂未找到有原文佐证的合适机构。' if zh else
                      'No suitable investor could be verified from the available disclosures.')
        return '\n\n'.join(blocks)

    disclosures = {}
    for event in result['events']:
        for name, ref in event['investors'].items():
            key = (name, event['company'], event['date'], ref['source'], ref['role'])
            disclosures[key] = (event.get('stage'), ref['published'])

    for row in result['shortlist']:
        proof = row['match_proof']
        name, company, url = row['name'], proof['company'], proof['source']
        key = (name, company, proof['date'], url, proof['role'])
        if key not in disclosures:
            raise ValueError('Missing investor-specific disclosure')
        stage, published = disclosures[key]
        overlap = proof['overlap']
        tags = (overlap.get('场景' if zh else 'application') or
                overlap.get('产品' if zh else 'product'))
        if not tags:
            raise ValueError('Missing evidence for recommendation')
        topic = text(tags[0])
        if not zh and topic in (term.split('|')[0] for term in TERMS.values()) and topic[1:2].islower():
            topic = topic[0].lower() + topic[1:]
        reason = f'曾投资{topic}相关项目。' if zh else f'Backed a company working on {topic}.'
        date = ('披露于 ' if zh else 'Reported ') + text(published)
        deal = [link(company, url), text(stage or proof.get('stage') or ''), text(proof['role']), date]
        blocks.append('## ' + text(name))
        blocks.append(reason + '  \n' + ' · '.join(filter(None, deal)))

    if result.get('tied_at_limit'):
        names = ('、' if zh else ', ').join(text(n) for n in result['tied_at_limit'])
        blocks.append(f'{names} 与名单中最后一家机构并列。' if zh else f'Also tied for the final spot — {names}')
    if result.get('coverage_check', {}).get('same_stage_proofs') == 0:
        blocks.append('所列案例中，尚未发现与本轮融资阶段一致的记录。' if zh else
                      'None of the linked deals confirms a match for the target stage.')
    return '\n\n'.join(blocks)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('result', type=Path, help='JSON produced by web_match.py with articles')
    args = parser.parse_args()
    try:
        print(render(json.loads(args.result.read_text(encoding='utf-8'))))
    except (OSError, ValueError, KeyError, TypeError, AttributeError, IndexError) as exc:
        sys.exit('Check the web_match result file: ' + str(exc))
