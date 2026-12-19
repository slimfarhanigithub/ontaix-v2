import { useEffect, useState } from 'react';

const NARROW = '(max-width: 899px)';

/** True below 900 px, kept current as the window is resized. */
export function usePhoneLayout(): boolean {
  const query = () => (typeof matchMedia === 'function' ? matchMedia(NARROW) : null);
  const [narrow, setNarrow] = useState(() => !!query()?.matches);
  useEffect(() => {
    const q = query();
    if (!q) return;
    const on = () => setNarrow(q.matches);
    q.addEventListener('change', on);
    return () => q.removeEventListener('change', on);
  }, []);
  return narrow;
}
