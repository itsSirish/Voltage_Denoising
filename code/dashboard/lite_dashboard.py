"""Remove residual panels and media references; retain native traces and playback."""
import json
import re


def lite_html(html):
    # Legacy wrappers can apply playback repair twice, duplicating this const.
    html = re.sub(r'(const lastCorrection = new WeakMap\(\);\s*){2,}',
                  'const lastCorrection = new WeakMap();\n', html)
    match = re.search(r'(<script id="payload" type="application/json">)(.*?)(</script>)', html, re.S)
    if match:
        payload = json.loads(match[2])
        payload['lite'] = True
        for method in payload['methods']:
            method['fovres'] = {}
            method['cropres'] = {}
        html = html[:match.start(2)] + json.dumps(payload, separators=(',', ':')) + html[match.end(2):]
    html = re.sub(r'<label>\s*<input\b[^>]*id="showFovResidual"[^>]*>.*?</label>', '', html, flags=re.S)
    html = re.sub(r'<div class="card" id="(?:fovrescard|rescard)"[^>]*>.*?</div>', '', html, flags=re.S)
    html = html.replace("['vraw', 'vden', 'vres', 'craw', 'cden', 'cres']", "['vraw', 'vden', 'craw', 'cden']")
    html = re.sub(r'\nfunction activeVideos\(\) \{[^\n]*\}\n', '\n', html)
    html = re.sub(r'function updateResidualPlayback\(\) \{.*?\n\}', '', html, flags=re.S)
    html = re.sub(r"\$\('showFovResidual'\)\.onchange = .*?\n\};", '', html, flags=re.S)
    html = html.replace('function cur() { return DEN[mi]; }',
                        "function cur() { return DEN[mi]; }\nfunction activeVideos() { return vids.filter(v => v.getAttribute('src')); }")
    html = re.sub(r'  const fsrc = .*?\n(?=  \$\(\'craw\'\))',
                  "  document.querySelector('.movies').classList.add('two');\n", html, flags=re.S)
    html = re.sub(r'  const rsrc = .*?\n(?=  loadedKey)', '', html, flags=re.S)
    html = re.sub(r'const _resCache = \{\};.*?(?=function rows\(\))', '', html, flags=re.S)
    html = re.sub(r",\s*\{ m: residualMethod\(\), color: '#8b949e', name: 'residual' \}", '', html)
    html = html.replace('Residual = denoised − raw. ', '')
    return html
