"""Run only with the disposable OTD API and Vite proxy in CI."""
import os
from pathlib import Path

if os.getenv('OTD_ISOLATED_TEST') != '1':
    raise SystemExit('Use the disposable integration workflow.')
from playwright.sync_api import sync_playwright, expect

# Mount the actual providers and settings dialog. Keep test controls out of dist/.
fixture = Path('wardrobe-check.html')
client = Path('wardrobe-check.jsx')
if fixture.exists() or client.exists():
    raise FileExistsError('Temporary test files already exist')
fixture.write_text('<div id="root"></div><script type="module" src="/wardrobe-check.jsx"></script>')
client.write_text('''
import React from 'react';
import { createRoot } from 'react-dom/client';
import { AuthProvider } from './src/context/AuthContext';
import { ThemeProvider, ClosetProvider } from './src/context/StudioProviders';
import { useAuth } from './src/hooks/useAuth';
import { useCloset } from './src/context/ClosetContext';
import { SettingsModal } from './src/components/ui/SettingsModal';
function Probe() {
  const [open, setOpen] = React.useState(false);
  const auth = useAuth();
  const {closet, addClosetItem} = useCloset();
  if (auth.isInitializing) return null;
  if (!auth.isAuthenticated) {
    const credentials = {email:'studio-ci@example.com', password:'SampleOnly-2026!'};
    return <><button onClick={() => auth.register({...credentials, name:'Test User'})}>Register</button>
      <button onClick={() => auth.login(credentials)}>Login</button></>;
  }
  function add() {
    const canvas = document.createElement('canvas');
    canvas.width = canvas.height = 32;
    canvas.getContext('2d').fillRect(0,0,32,32);
    addClosetItem({name:'Black tee', color:'black', category:'tops', subType:'tee',
      brand:'Sample', fit:'Regular', formality:1, icon:'T', imageUrl:canvas.toDataURL('image/jpeg')});
  }
  return <><button onClick={add}>Add sample</button>
    <span data-testid="count">{closet.length}</span>
    {closet.map(i => <img alt={i.name} key={i.id} src={i.imageUrl} />)}
    <button onClick={() => setOpen(true)}>Open settings</button>
    <SettingsModal isOpen={open} onClose={() => setOpen(false)} /></>;
}
createRoot(document.getElementById('root')).render(
  <ThemeProvider><AuthProvider><ClosetProvider><Probe /></ClosetProvider></AuthProvider></ThemeProvider>);
''')

try:
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel='chrome')
        for action in ['Register', 'Login']:
            page = browser.new_page()
            page.on('pageerror', lambda error: print('Browser error', error.name))
            page.goto('http://127.0.0.1:5173/wardrobe-check.html')
            page.get_by_role('button', name=action, exact=True).click(timeout=15000)
            if action == 'Register':
                page.get_by_role('button', name='Add sample').click(timeout=12000)
            page.get_by_role('button', name='Open settings').click(timeout=12000)
            sync = page.get_by_role('button', name='Sync new items')
            expect(sync).to_be_visible(timeout=12000)
            consent = page.get_by_role('checkbox', name='Include local photos')
            expect(consent).not_to_be_checked()
            if action == 'Register':
                expect(page.get_by_test_id('count')).to_have_text('1')
                sync.click()
                expect(page.get_by_text('1 items uploaded · 1 in account')).to_be_visible()
                consent.check()
                sync.click()
                expect(page.get_by_text('1 photos uploaded', exact=False)).to_be_visible()
                expect(consent).not_to_be_checked()
            else:
                expect(page.get_by_test_id('count')).to_have_text('0')
                sync.click()
                expect(page.get_by_text('0 items uploaded · 1 in account')).to_be_visible()
                expect(page.get_by_test_id('count')).to_have_text('1')
                img = page.get_by_alt_text('Black tee')
                assert '/wardrobe/images/' in img.get_attribute('src')
                expect(img).to_have_js_property('naturalWidth', 32)
            page.close()
        browser.close()
        print('Browser wardrobe sync, opt-in JPEG and second session verified')
finally:
    client.unlink(missing_ok=True)
    fixture.unlink(missing_ok=True)
