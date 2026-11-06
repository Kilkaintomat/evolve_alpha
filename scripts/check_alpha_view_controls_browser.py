"""Browser regression check against two completed explorer runs (Playwright)."""
import argparse
import json
from pathlib import Path

from playwright.sync_api import expect, sync_playwright


def check(base, run, chromium, output):
    output.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(executable_path=chromium, args=[
            '--no-sandbox', '--disable-dev-shm-usage', '--disable-gpu'])
        page = browser.new_page(viewport={'width': 1440, 'height': 1050})
        errors, requests = [], []
        page.on('pageerror', lambda error: errors.append(str(error)))
        page.on('request', lambda request: requests.append(request.url) if '/api/' in request.url else None)
        expect.set_options(timeout=60000)
        page.goto(f'{base}/?run={run}')
        expect(page.locator('#connection-status')).to_have_class('connection-status connected')
        expect(page.locator('#comparison-table tbody tr')).to_have_count(6)
        page.locator('#pause-button').click()
        expect(page.locator('#custom-date-controls')).to_be_hidden()
        expect(page.locator('#apply-method')).to_be_disabled()

        # Selecting Custom must visibly reveal an editor and move keyboard focus.
        before = page.locator('#series-period').inner_text()
        graph = page.locator('#equity-chart').inner_html()
        page.select_option('#period-preset', 'custom')
        expect(page.locator('#custom-date-controls')).to_be_visible()
        expect(page.locator('#date-from')).to_be_focused()
        page.fill('#date-from', '2026-02-02')
        page.fill('#date-to', '2026-04-30')
        expect(page.locator('#series-period')).to_have_text(before)
        count = len(requests)
        page.locator('#apply-period').click()
        expect(page.locator('#series-period')).to_contain_text('апр.')
        assert page.locator('#equity-chart').inner_html() != graph
        assert len(requests) == count, 'Window change should reuse loaded observations'
        custom_period = page.locator('#series-period').inner_text()

        page.fill('#date-from', '2026-05-01')
        page.locator('#date-from').press('Enter')
        expect(page.locator('#controls-error')).to_contain_text('не позже')
        expect(page.locator('#series-period')).to_have_text(custom_period)
        page.fill('#date-from', '2010-01-01')
        page.locator('#apply-period').click()
        expect(page.locator('#controls-error')).to_contain_text('Доступны даты')
        page.fill('#date-from', '2026-03-02')
        page.locator('#date-to').press('Enter')
        expect(page.locator('#series-period')).to_contain_text('мар.')
        expect(page.locator('#controls-error')).to_be_hidden()
        page.select_option('#period-preset', '2026')
        expect(page.locator('#custom-date-controls')).to_be_hidden()
        expect(page.locator('#date-to')).to_have_value('2026-10-30')
        expect(page.locator('#active-period')).to_contain_text('2026')
        print('Custom date selection, redraw and validation passed', flush=True)

        # Edits do not change active results. A refresh must not apply/reset drafts.
        fixed = page.locator('#fixed-parameters').text_content()
        name = page.locator('#entity-name').inner_text()
        url = page.url
        count = len(requests)
        page.select_option('#universe-select', '20')
        page.select_option('#scenario-select', 'stress2x')
        expect(page.locator('#fixed-parameters')).to_have_text(fixed)
        expect(page.locator('#entity-name')).to_have_text(name)
        expect(page.locator('#settings-note')).to_contain_text('неприменённые')
        assert len(requests) == count and page.url == url
        page.locator('#refresh-button').click()
        expect(page.locator('#refresh-button')).not_to_have_attribute('aria-busy', 'true')
        expect(page.locator('#scenario-select')).to_have_value('stress2x')
        expect(page.locator('#fixed-parameters')).to_have_text(fixed)
        page.locator('#reset-method').click()
        expect(page.locator('#universe-select')).to_have_value('90')
        expect(page.locator('#scenario-select')).to_have_value('hard')
        expect(page.locator('#apply-method')).to_be_disabled()

        page.select_option('#universe-select', '20')
        page.select_option('#scenario-select', 'stress2x')
        page.locator('#apply-method').click()
        expect(page.locator('#refresh-button')).not_to_have_attribute('aria-busy', 'true')
        expect(page.locator('#entity-content')).to_be_visible()
        expect(page.locator('#fixed-parameters')).to_contain_text('Топ-20')
        expect(page.locator('#fixed-parameters')).to_contain_text('×2')
        expect(page.locator('#fixed-costs')).to_contain_text('Комиссия 20 б.п.')
        expect(page.locator('#fixed-costs')).to_contain_text('Заём акций: 2%')
        assert '.u20.stress2x.' in page.url
        expect(page.locator('#entity-name')).to_contain_text('топ-20 · издержки ×2')
        for link in page.locator('#entities-list button').all():
            expect(link).to_contain_text('топ-20 · издержки ×2')
        print('Draft, cancel and atomic parameter apply passed', flush=True)

        # Method, universe and cost changes are applied together, retaining dates.
        page.select_option('#cadence-select', 'monthly')
        page.select_option('#universe-select', '50')
        expect(page.locator('#fixed-parameters')).to_contain_text('Раз в неделю')
        page.locator('#apply-method').click()
        expect(page.locator('#fixed-parameters')).to_contain_text('Раз в месяц')
        expect(page.locator('#refresh-button')).not_to_have_attribute('aria-busy', 'true')
        expect(page.locator('#entity-content')).to_be_visible()
        expect(page.locator('#fixed-parameters')).to_contain_text('Топ-50')
        expect(page.locator('#fixed-parameters')).to_contain_text('×2')
        expect(page.locator('#period-preset')).to_have_value('2026')
        expect(page.locator('#active-period')).to_contain_text('2026')
        page.reload()
        expect(page.locator('#connection-status')).to_have_class('connection-status connected')
        expect(page.locator('#cadence-select')).to_have_value('monthly')
        expect(page.locator('#universe-select')).to_have_value('50')
        expect(page.locator('#scenario-select')).to_have_value('stress2x')
        expect(page.locator('#entity-name')).to_contain_text('топ-50 · издержки ×2')

        page.select_option('#period-preset', 'custom')
        page.screenshot(path=str(output / 'controls-desktop.png'))
        page.set_viewport_size({'width': 390, 'height': 844})
        page.locator('#period-preset').scroll_into_view_if_needed()
        page.screenshot(path=str(output / 'controls-mobile.png'))
        assert not page.evaluate('document.documentElement.scrollWidth > innerWidth')
        expect(page.locator('#date-from')).to_be_visible()
        assert not errors, errors
        browser.close()
        result = {'passed': True, 'base': base, 'browser_errors': errors, 'checks': [
            'custom dates reveal editor and focus', 'apply and Enter redraw charts',
            'cached date redraw uses no HTTP', 'invalid intervals preserve results',
            'year presets clipped to available history', 'pending parameters preserve results',
            'refresh preserves drafts', 'cancel restores fixed parameters',
            'universe and costs applied together', 'stress leaves borrow at 2%',
            'cadence switch preserves dates and chosen parameters',
            'reload preserves fixed parameters', 'mobile layout has no overflow']}
        (output / 'controls.json').write_text(json.dumps(result, ensure_ascii=False, indent=2))
        print(json.dumps(result, ensure_ascii=False), flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--base', default='http://127.0.0.1:8870')
    parser.add_argument('--run', default='6554cf9ea83d')
    parser.add_argument('--chromium', required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    check(args.base, args.run, args.chromium, args.output)
