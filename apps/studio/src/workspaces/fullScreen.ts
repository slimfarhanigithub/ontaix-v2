/** Full screen of the picture of an editor (key F): the picture alone fills the screen, and F again leaves it. */

/** The picture of the editor on the page; null on any other page. */
export const picture = (): HTMLElement | null => document.querySelector<HTMLElement>('[data-testid="editor-picture"]');

export function toggleFullScreen(): void {
  if (document.fullscreenElement) {
    void document.exitFullscreen();
    return;
  }
  const el = picture();
  if (el) void el.requestFullscreen?.();
}
