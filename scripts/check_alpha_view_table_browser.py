"""Check table pool selection, Calmar, help and custom costs on a real run."""
import argparse
import json
import math
import urllib.request
from pathlib import Path

from playwright.sync_api import expect, sync_playwright


def check(base, run, chromium, output):
    output.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(executable_path=chromium, args=[
            '--no-sandbox', '--disable-dev-shm-usage', '--disable-gpu'])
        page = browser.new_page(viewport={'width': 1500, 'height': 1050})
        errors, requests = [], []
        page.on('pageerror', lambda error: errors.append(str(error)))
        page.on('request', lambda request: requests.append(request.url))
        expect.set_options(timeout=180000)
        page.goto(f'{base}/?run={run}&entity=F20_SN.u90.hard')
        expect(page.locator('#connection-status')).to_have_class('connection-status connected')
        expect(page.locator('#comparison-table input[type=checkbox]')).to_have_count(14)
        expect(page.locator('.explorer-controls input[type=checkbox]:not(#weekdays-only)')).to_have_count(0)
        expect(page.locator('#metric-cards .metric-card')).to_have_count(6)
        calmar = page.locator('#metric-cards .metric-card').filter(has=page.locator('h3', has_text='Кальмар'))
        expect(calmar).to_be_visible()
        expect(page.locator('#comparison-table thead')).to_contain_text('Кальмар')
        expect(page.locator('#research-panel')).to_be_hidden()
        assert not any('.c100000' in url or '.c300000' in url for url in requests), 'Capacity study must not run on load'
        page.select_option('#period-preset', '2026')
        with urllib.request.urlopen(f'{base}/api/runs/{run}/entities/F20_SN.u90.hard?max_points=10000') as response:
            raw = json.load(response)
        metrics = page.evaluate('rows => window.AlphaViewAnalysis.window(rows,1000000,252,"2026-01-01","2026-10-30").metrics', raw['series'])
        assert math.isclose(metrics['calmar'], metrics['cagr'] / abs(metrics['max_drawdown']), abs_tol=1e-12)
        assert math.isclose(float(calmar.locator('.metric-value').inner_text().replace(',', '.')), metrics['calmar'], abs_tol=.005)
        from alpha_view.metrics import summarize
        expected = summarize([r for r in raw['series'] if '2026-01-01' <= r['time'][:10] <= '2026-10-30'], 1e6)
        assert math.isclose(metrics['calmar'], expected['calmar'], abs_tol=1e-11)
        for rows in [[], [{'time': '2026-01-01', 'net_return': .1, 'turnover': 0}]]:
            assert page.evaluate('rows => window.AlphaViewAnalysis.window(rows,1000000,252).metrics.calmar', rows) is None
        print('Calmar: card, table, window and Python parity', flush=True)

        page.click('#help-button')
        expect(page.locator('#help-dialog')).to_be_visible()
        expect(page.locator('#help-dialog')).to_contain_text('Кальмар (Calmar)')
        page.keyboard.press('Escape')
        expect(page.locator('#help-dialog')).not_to_be_visible()
        expect(page.locator('#help-button')).to_be_focused()

        before = page.url
        page.click('#clear-alphas')
        expect(page.locator('#show-selected-pool')).to_be_disabled()
        page.locator('#comparison-table input[value=F20_SN]').check()
        page.locator('#comparison-table input[value=E01_liq40]').focus()
        page.keyboard.press('Space')
        expect(page.locator('#comparison-table input:checked')).to_have_count(2)
        assert page.url == before
        expect(page.locator('#research-panel')).to_be_hidden()
        expect(page.locator('#entity-name')).to_contain_text('F20_SN')
        page.click('#refresh-button')
        expect(page.locator('#refresh-button')).not_to_have_attribute('aria-busy', 'true')
        expect(page.locator('#comparison-table input:checked')).to_have_count(2)
        page.click('#show-selected-pool')
        expect(page.locator('#entity-kind')).to_have_text('ОБЩИЙ ПОРТФЕЛЬ')
        expect(page.locator('#entity-content')).to_be_visible()
        expect(page.locator('#refresh-button')).not_to_have_attribute('aria-busy', 'true')
        assert 'pool.u90.hard.E01_liq40.F20_SN' in page.url
        page.locator('.comparison-panel').scroll_into_view_if_needed()
        page.screenshot(path=str(output/'selection-desktop.png'))
        print('Two table checkboxes combine; drafts survive refresh and keyboard input works', flush=True)

        page.click('#show-correlations')
        expect(page.locator('#research-panel')).to_be_visible()
        expect(page.locator('#research-charts .chart')).to_have_count(2)
        expect(page.locator('#correlation-table tbody tr')).to_have_count(2)
        expect(page.locator('#correlation-table tbody td')).to_have_count(4)
        samples = []
        for signal in ['E01_liq40', 'F20_SN']:
            with urllib.request.urlopen(f'{base}/api/runs/{run}/entities/{signal}.u90.hard?max_points=10000') as response:
                data = json.load(response)
            samples.append({'capital': 1e6, 'series': data['series']})
        correlated = page.evaluate('items => window.AlphaViewAnalysis.correlations(items,"2026-01-01","2026-10-30")', samples)
        import numpy as np
        expected_corr = np.corrcoef(correlated['daily'])
        np.testing.assert_allclose(correlated['matrix'], expected_corr, atol=1e-12)
        # Missing sessions are intersected, zero-PnL days retained, constant
        # signals undefined. Use dollar PnL increments distinct from returns.
        desired = [[2, -3, 1, 0], [-2, 3, -1, 0], [0, 0, 0, 0]]
        small = []
        for increments in desired:
            nav, rows = 100., []
            for day, pnl in enumerate(increments, 1):
                rows.append({'time': f'2026-01-0{day}', 'net_return': pnl / nav})
                nav += pnl
            small.append({'capital': 100, 'series': rows})
        result = page.evaluate('items => window.AlphaViewAnalysis.correlations(items)', small)
        assert result['matrix'][0][1] == -1 and result['matrix'][2] == [None, None, None]
        assert len(result['dates']) == 4
        small[1]['series'].pop()
        result = page.evaluate('items => window.AlphaViewAnalysis.correlations(items)', small)
        assert len(result['dates']) == 3
        displayed = float(page.locator('#correlation-table tbody tr').first.locator('td').nth(1).inner_text().replace(',', '.'))
        assert math.isclose(displayed, expected_corr[0, 1], abs_tol=.005)
        page.locator('#research-panel').scroll_into_view_if_needed()
        page.screenshot(path=str(output/'correlations-desktop.png'))
        page.select_option('#period-preset', '2025')
        expect(page.locator('#research-panel')).to_be_hidden()
        page.select_option('#period-preset', '2026')
        expect(page.locator('#research-panel')).to_be_hidden()
        print('On-demand charts and daily PnL correlations match NumPy; date edits require a new click', flush=True)

        fixed = page.locator('#fixed-parameters').text_content()
        page.fill('#cost-multiplier', '1.5')
        expect(page.locator('#scenario-select')).to_have_value('custom')
        expect(page.locator('#fixed-parameters')).to_have_text(fixed)
        page.click('#apply-method')
        expect(page.locator('#fixed-parameters')).to_contain_text('×1,5')
        expect(page.locator('#fixed-costs')).to_contain_text('Комиссия 15 б.п.')
        expect(page.locator('#fixed-costs')).to_contain_text('заём акций 2%')
        expect(page.locator('#entity-content')).to_be_visible()
        expect(page.locator('#refresh-button')).not_to_have_attribute('aria-busy', 'true')
        assert 'pool.u90.cost150.E01_liq40.F20_SN' in page.url
        with urllib.request.urlopen(f'{base}/api/runs/{run}/entities/pool.u90.cost150.E01_liq40.F20_SN?max_points=10000') as response:
            custom = json.load(response)
        execution = custom['entity']['metadata']['execution']
        assert execution['cost_multiplier'] == 1.5 and execution['borrow_rate'] == .02
        assert sum(r['weekend_trades'] for r in custom['series']) == 0
        page.fill('#cost-multiplier', '10.01')
        page.click('#apply-method')
        expect(page.locator('#controls-error')).to_contain_text('от 0 до 10')
        expect(page.locator('#fixed-parameters')).to_contain_text('×1,5')
        page.click('#reset-method')
        expect(page.locator('#cost-multiplier')).to_have_value('1.5')
        page.reload()
        expect(page.locator('#connection-status')).to_have_class('connection-status connected')
        expect(page.locator('#cost-multiplier')).to_have_value('1.5')
        expect(page.locator('#comparison-table input:checked')).to_have_count(2)
        print('Custom costs execute, leave borrow/calendar fixed and survive reload', flush=True)

        # Opening a single alpha must not alter the selected pool.
        page.locator('#comparison-table tbody tr').filter(has=page.locator('input[value=F20_SN]')).locator('button').click()
        expect(page.locator('#entity-kind')).to_have_text('АЛЬФА')
        expect(page.locator('#entity-content')).to_be_visible()
        expect(page.locator('#refresh-button')).not_to_have_attribute('aria-busy', 'true')
        assert 'F20_SN.u90.cost150' in page.url
        expect(page.locator('#comparison-table input:checked')).to_have_count(2)
        page.reload()
        expect(page.locator('#connection-status')).to_have_class('connection-status connected')
        expect(page.locator('#cost-multiplier')).to_have_value('1.5')
        expect(page.locator('#entity-name')).to_contain_text('F20_SN')
        expect(page.locator('#metric-cards .drawdown-value')).to_have_css('color', 'rgb(180, 83, 9)')
        page.locator('#method-controls').scroll_into_view_if_needed()
        page.screenshot(path=str(output/'costs-calmar-desktop.png'))
        page.set_viewport_size({'width': 390, 'height': 844})
        page.locator('#method-controls').scroll_into_view_if_needed()
        assert not page.evaluate('document.documentElement.scrollWidth > innerWidth')
        page.screenshot(path=str(output/'controls-mobile.png'))
        page.click('#help-button')
        expect(page.locator('#help-dialog')).to_be_visible()
        assert not page.evaluate('document.querySelector("#help-dialog").scrollWidth > document.querySelector("#help-dialog").clientWidth')
        page.screenshot(path=str(output/'help-mobile.png'))
        assert not errors, errors
        (output/'table-controls.json').write_text(json.dumps({'passed': True, 'base': base,
            'browser_errors': errors, 'calmar_2026': metrics['calmar'], 'execution': execution}, ensure_ascii=False, indent=2))
        browser.close()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--base', required=True)
    parser.add_argument('--run', required=True)
    parser.add_argument('--chromium', required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    check(args.base, args.run, args.chromium, args.output)
