import { expect, test } from '../../apps/studio/test-support/playwright';
import { prepare, sceneText } from './harness';

test('a dialog loses Cancel even when the changed pixels fit inside the image tolerance', async ({ page }) => {
  await page.setContent('<dialog open><button>Cancel</button><button>Open</button></dialog>');
  const before = await sceneText(page);
  expect(before).toContain('button "Cancel"');
  const cancel = page.getByRole('button', { name: 'Cancel' });
  await cancel.evaluate((button) => button.remove());
  expect(await sceneText(page)).not.toContain('button "Cancel"');
});

test('a dialog button that stays in the accessibility tree can disappear from view', async ({ page }) => {
  await page.setContent('<dialog open><button>Cancel</button><button>Open</button></dialog>');
  const before = await sceneText(page);
  const cancel = page.getByRole('button', { name: 'Cancel' });
  for (const style of ['opacity: 0', 'transform: translateX(-3000px)']) {
    await cancel.evaluate((button, css) => button.setAttribute('style', css), style);
    expect.soft(await sceneText(page)).not.toBe(before);
  }
});

test('the visible switch label can change while the switch remains checked', async ({ page }) => {
  await page.setContent('<button role="switch" aria-checked="true">Alerts</button><span aria-hidden="true">Enabled</span>');
  const before = await sceneText(page);
  await page.locator('span').evaluate((label) => { label.textContent = 'Disabled'; });
  expect(await sceneText(page)).not.toBe(before);
});

test('a translucent full-canvas overlay preserves labels while a clear drops the previous frame', async ({ page }) => {
  await prepare(page);
  await page.goto('about:blank');
  await page.setContent('<canvas width="200" height="100"></canvas>');
  await page.evaluate(() => {
    const ctx = document.querySelector('canvas')!.getContext('2d')!;
    requestAnimationFrame(() => {
      ctx.fillText('Previous', 20, 20);
      ctx.clearRect(0, 0, 200, 100);
      ctx.fillText('Current', 20, 20);
      ctx.fillStyle = 'rgba(0,0,0,0.2)';
      ctx.fillRect(0, 0, 200, 100);
      ctx.fillText('Outside', 400, 20);
    });
  });
  const result = await sceneText(page);
  expect(result).not.toContain('Previous');
  expect(result).not.toContain('Outside');
  expect(result).toContain('Current');
});

test('a measured canvas label may wrap without hiding changed, missing or independent text', async ({ page }) => {
  await prepare(page);
  await page.goto('about:blank');
  await page.setContent('<canvas width="240" height="120"></canvas>');
  const render = async (lines: string[], measured = true) => {
    await page.evaluate(({ lines, measured }) => {
      const ctx = document.querySelector('canvas')!.getContext('2d')!;
      requestAnimationFrame(() => {
        ctx.clearRect(0, 0, 240, 120);
        ctx.font = '12px sans-serif';
        ctx.textAlign = 'center';
        if (measured) ctx.measureText(lines.join(' '));
        lines.forEach((line, i) => ctx.fillText(line, 120, 25 + i * 14));
      });
    }, { lines, measured });
    return sceneText(page);
  };
  const full = await render(['Data warehouse']);
  expect(full).toContain('text: "Data warehouse"');
  expect(await render(['Data', 'warehouse'])).toBe(full);
  expect(await render(['Data', 'warehouse'], false)).not.toBe(full);
  expect(await render(['Data', 'lake'])).not.toBe(full);
  expect(await render(['Data'])).not.toBe(full);
});
