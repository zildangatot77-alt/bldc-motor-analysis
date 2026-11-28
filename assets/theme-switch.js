// This component only invokes the application's own native appearance controls.
// It does not change global Python configuration, React stores or browser secrets.
export default function (component) {
  const { parentElement, data, setStateValue } = component;
  const control = parentElement.querySelector('.pp-theme-switch');
  if (!control) return;
  // A data update may run this function again without unmounting its DOM.
  // Replace the old listeners rather than stacking multiple native menu clicks.
  control.ppThemeCleanup?.();
  const buttons = Array.from(control.querySelectorAll('[data-theme-mode]'));
  const feedback = control.querySelector('.pp-theme-feedback');
  let disposed = false;
  let switching = false;
  let lastSent = data?.mode === 'dark' ? 'dark' : 'light';
  let pendingRefresh = 0;

  const actualMode = () => {
    const app = document.querySelector('.stApp');
    if (!app) return lastSent;
    const scheme = getComputedStyle(app).colorScheme;
    return scheme === 'dark' ? 'dark' : 'light';
  };
  const sync = () => {
    if (disposed) return;
    const mode = actualMode();
    buttons.forEach((button) => button.setAttribute('aria-pressed', String(button.dataset.themeMode === mode)));
    if (lastSent !== mode) {
      lastSent = mode;
      setStateValue('mode', mode);
    }
  };
  const refreshSoon = () => {
    if (pendingRefresh) cancelAnimationFrame(pendingRefresh);
    pendingRefresh = requestAnimationFrame(() => { if (!switching) sync(); });
  };
  const pause = (duration) => new Promise((resolve) => setTimeout(resolve, duration));
  const nativeMenuButton = () => document.querySelector('[data-testid="stMainMenuButton"]')
    || document.querySelector('button[aria-label="Main menu"]');
  const nativeAppearanceButton = (mode) => {
    const label = mode === 'dark' ? 'Dark' : 'Light';
    return document.querySelector(`[data-testid="stMainMenuItem-theme-${label}"]`)
      || Array.from(document.querySelectorAll('[role="menuitemradio"]')).find((button) => button.textContent.trim().endsWith(label));
  };
  const closeNativeMenu = () => {
    const appearanceVisible = nativeAppearanceButton('light') || nativeAppearanceButton('dark');
    if (appearanceVisible) document.dispatchEvent(new KeyboardEvent('keydown', {key:'Escape', bubbles:true}));
  };

  const choose = async (mode) => {
    if (switching || disposed) return;
    feedback.textContent = '';
    if (actualMode() === mode) { closeNativeMenu(); sync(); return; }
    switching = true;
    buttons.forEach((button) => { button.disabled = true; });
    try {
      const trigger = nativeMenuButton();
      if (!trigger) throw new Error('native menu unavailable');
      let nativeButton=nativeAppearanceButton(mode);
      if (!nativeButton) trigger.click();
      for (let attempt=0; attempt<25 && !disposed; attempt++) {
        nativeButton=nativeAppearanceButton(mode);
        if (nativeButton) break;
        await pause(40);
      }
      if (!nativeButton) throw new Error('native appearance control unavailable');
      nativeButton.click();
      // Close while the native radio is still mounted. A theme change can
      // rerender this component before the asynchronous confirmation resumes.
      nativeMenuButton()?.click();
      for (let attempt=0; attempt<50 && !disposed; attempt++) {
        if (actualMode() === mode) break;
        await pause(40);
      }
      if (disposed) return;
      if (actualMode() !== mode) throw new Error('native appearance did not change');
      closeNativeMenu();
      sync();
    } catch (_) {
      if (!disposed) {
        feedback.textContent='Pilih Light atau Dark melalui menu ⋮ di kanan atas.';
        const trigger=nativeMenuButton();
        if (trigger && !nativeAppearanceButton('light') && !nativeAppearanceButton('dark')) trigger.click();
      }
    } finally {
      switching=false;
      buttons.forEach((button) => { button.disabled=false; });
    }
  };
  const handlers=buttons.map((button) => {
    const handler=(event) => {
      event.preventDefault();
      event.stopPropagation();
      choose(button.dataset.themeMode);
    };
    button.addEventListener('click',handler);
    return [button,handler];
  });
  const observer=new MutationObserver(refreshSoon);
  const app=document.querySelector('.stApp');
  if (app) observer.observe(app,{attributes:true,attributeFilter:['class','style']});
  // Initial native/browser preference can arrive after Python's first render.
  const initialTimer=setTimeout(() => { if (!switching) sync(); },150);
  sync();
  const cleanup = () => {
    disposed=true;
    observer.disconnect();
    clearTimeout(initialTimer);
    if (pendingRefresh) cancelAnimationFrame(pendingRefresh);
    handlers.forEach(([button,handler]) => button.removeEventListener('click',handler));
  };
  control.ppThemeCleanup=cleanup;
  return cleanup;
}
