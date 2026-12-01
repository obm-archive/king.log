"""기능정의서 캡처 생성: 목업을 PC·태블릿·모바일 폭으로 열어 화면별 이미지를 docs/guide/img에 저장한다.
사용: python3 scripts/capture_guide.py   (docs를 임시 서버로 띄우고 크롬으로 촬영)"""
import io, subprocess, sys, time, pathlib
from playwright.sync_api import sync_playwright
from PIL import Image

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / 'docs' / 'guide' / 'img'
PORT = 8765
_buf = io.BytesIO(); Image.new('RGB', (16, 9), (224, 224, 224)).save(_buf, 'PNG'); PLACEHOLDER = _buf.getvalue()
DEVICES = {'pc': (1440, 900), 'tab': (900, 1100), 'mo': (390, 844)}

# (파일명, 해시, 촬영 전 클릭할 선택자 목록)
# 토스트(2초)가 사라진 뒤 찍어야 하는 캡처
WAIT = {'members-empty': 2400, 'ops-empty': 2400}
# 목업 기본 데이터에 없는 상태는 촬영할 때만 실패 방송을 덧붙인다 (목업 코드는 바꾸지 않는다)
EXTRA_FAILS = {'ops-fail-many': 10}


def with_fails(n):
    reasons = ['수집 실패', '전사 실패', '요약 실패', '성인 인증 필요', '기타']
    rows = ''.join("{ id: %d, title: '실패한 방송 예시 %d', hidden: true, st: '대기', cls: '', vods: [{ no: %d, title: '실패한 방송 예시 %d', st: '실패', cls: 'is-danger', start: '2026-11-2%d 20:10:40', end: '', reason: '%s' }] },\n" % (16400000 + i, i, 16400000 + i, i, i % 9, reasons[i % 5]) for i in range(1, n + 1))

    def patch(route):
        r = route.fetch()
        route.fulfill(response=r, body=r.text().replace('    ops: [\n', '    ops: [\n' + rows, 1))
    return patch

JOBS = [
    ('intro-home',             'home?r=user', []),
    ('members-pending',        'members?r=admin&t=pending', []),
    ('members-pending-sel',    'members?r=admin&t=pending', ['[data-sel="m1"]', '[data-sel="m2"]']),
    ('members-ok',             'members?r=admin&t=ok', []),
    ('members-out',            'members?r=admin&t=out', []),
    ('members-withdraw-modal', 'members?r=admin&t=ok', ['[data-act="withdraw"]']),
    ('members-toast-approve',  'members?r=admin&t=pending', ['[data-act="m-approve"]']),
    ('members-toast-reject',   'members?r=admin&t=pending', ['[data-act="m-reject"]']),
    ('members-toast-withdraw', 'members?r=admin&t=ok', ['[data-act="withdraw"]', '[data-act="confirm-yes"]']),
    ('login-user',       'login', []),
    ('login-empty',      'login', ['[data-act="login-user"]']),
    ('login-error',      'login?s=error', []),
    ('login-pending',    'login?s=pending', []),
    ('login-rejected',   'login?s=rejected', []),
    ('login-expired',    'login?s=expired', []),
    ('signup-form',      'login?tab=signup', []),
    ('signup-empty',     'login?tab=signup', ['[data-act="signup"]']),
    ('signup-pw',        'login?tab=signup', ['fill:[data-f="nick"]||새닉네임', 'fill:[data-f="pw"]||0000', '[data-act="grade"][data-v="Y"]', 'fill:[data-f="link"]||https://cafe.naver.com/test', '[data-act="signup"]']),
    ('signup-dup',       'login?tab=signup', ['fill:[data-f="nick"]||회원05', 'fill:[data-f="pw"]||1234', '[data-act="grade"][data-v="Y"]', 'fill:[data-f="link"]||https://cafe.naver.com/test', '[data-act="signup"]']),
    ('signup-done',      'login?tab=signup&s=done', []),
    ('me-user',          'me?r=user', []),
    ('glossary-user',         'glossary?r=user', []),
    ('glossary-admin',        'glossary?r=admin', []),
    ('glossary-add-modal',    'glossary?r=user', ['[data-act="term-add"]']),
    ('glossary-edit-modal',   'glossary?r=user', ['[data-act="term-edit"]']),
    ('glossary-empty-input',  'glossary?r=user', ['[data-act="term-add"]', '[data-act="term-save"]']),
    ('glossary-dup',          'glossary?r=user', ['[data-act="term-add"]', 'fill:[data-f="tname"]||전 형우', 'fill:[data-f="tdesc"]||설명', '[data-act="term-save"]']),
    ('glossary-member',       'glossary?r=user', ['[data-act="term-add"]', 'fill:[data-f="tname"]||회원 01', 'fill:[data-f="tdesc"]||설명', '[data-act="term-save"]']),
    ('glossary-toast-save',   'glossary?r=user', ['[data-act="term-add"]', 'fill:[data-f="tname"]||새용어', 'fill:[data-f="tdesc"]||설명', '[data-act="term-save"]']),
    ('glossary-delete-modal', 'glossary?r=user', ['[data-act="term-del"]']),
    ('glossary-toast-delete', 'glossary?r=user', ['[data-act="term-del"]', '[data-act="confirm-yes"]']),
    ('glossary-sel',          'glossary?r=user', ['[data-sel^="g"]']),
    ('glossary-empty',        'glossary?r=user', ['[data-sel="g1"]', '[data-sel="g4"]', '[data-sel="g7"]', '[data-sel="g10"]', '[data-act="gdel-bulk"]', '[data-act="confirm-yes"]']),
    ('post-user',        'post?r=user', []),
    ('ops-all',          'ops?r=admin&t=all', []),
    ('ops-done',         'ops?r=admin&t=done', []),
    ('ops-todo',         'ops?r=admin&t=todo', []),
    ('ops-fail-open',    'ops?r=admin&t=all', ['[data-act="fail-toggle"]']),
    ('ops-fail-many',    'ops?r=admin&t=all', ['[data-act="fail-toggle"]']),
    ('ops-sel',          'ops?r=admin&t=all', ['[data-sel="o16358201"]']),
    ('ops-toast-hide',   'ops?r=admin&t=all', ['[data-act="ops-hide"]']),
    ('ops-toast-show',   'ops?r=admin&t=all', ['[data-act="ops-show"]']),
    ('ops-toast-redo',   'ops?r=admin&t=all', ['[data-act="post-redo"]']),
    ('ops-toast-postredo', 'ops?r=admin&t=all', ['[data-act="ops-redo"]']),
    ('ops-delete-modal', 'ops?r=admin&t=all', ['[data-act="ops-del"]']),
    ('ops-toast-delete', 'ops?r=admin&t=all', ['[data-act="ops-del"]', '[data-act="confirm-yes"]']),
    ('ops-empty',        'ops?r=admin&t=done', ['[data-act="pub"][data-v="hide"]', '[data-act="ops-show"]']),
    ('members-empty',          'members?r=admin&t=ok', ['[data-act="idle"][data-v="90"]', '[data-act="withdraw"]', '[data-act="confirm-yes"]']),
]

ONLY = set(sys.argv[1:])  # 인자로 파일명을 주면 해당 캡처만 다시 만든다


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    srv = subprocess.Popen([sys.executable, '-m', 'http.server', str(PORT), '-d', str(ROOT / 'docs')], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(1)
    try:
        with sync_playwright() as p:
            b = p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox'])
            for dev, (w, h) in DEVICES.items():
                ctx = b.new_context(viewport={'width': w, 'height': h})
                page = ctx.new_page()
                # 치지직 썸네일 CDN은 외부 요청이라 막히므로 회색 자리표시 이미지로 대체한다
                ctx.route('**/*', lambda route: route.fulfill(status=200, content_type='image/png', body=PLACEHOLDER)
                          if route.request.resource_type == 'image' and 'localhost' not in route.request.url else route.continue_())
                for name, hash_, clicks in JOBS:
                    if ONLY and name not in ONLY:
                        continue
                    if name in EXTRA_FAILS:
                        page.route('**/mockup/app.js', with_fails(EXTRA_FAILS[name]))
                    page.goto(f'http://localhost:{PORT}/mockup/index.html#/{hash_}')
                    page.reload()
                    page.wait_for_selector('.header, .auth')
                    for sel in clicks:
                        if sel.startswith('fill:'):  # 'fill:선택자||입력값'
                            target, text = sel[5:].split('||', 1)
                            page.fill(target, text)
                        else:
                            page.locator(sel).locator("visible=true").first.click()
                    page.wait_for_timeout(WAIT.get(name, 150))
                    png = page.screenshot()
                    Image.open(io.BytesIO(png)).convert('RGB').save(OUT / f'{name}-{dev}.webp', 'WEBP', quality=82)
                    if name in EXTRA_FAILS:
                        page.unroute('**/mockup/app.js')
                    print('saved', f'{name}-{dev}.webp')
                ctx.close()
            b.close()
    finally:
        srv.terminate()

main()
