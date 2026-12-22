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
import './src/index.css';
import { BrowserRouter } from 'react-router-dom';
import { AppStudio } from './src/components/AppStudio';
import { createRoot } from 'react-dom/client';
import { AuthProvider } from './src/context/AuthContext';
import { ThemeProvider, ClosetProvider } from './src/context/StudioProviders';
import { useAuth } from './src/hooks/useAuth';
import { useCloset } from './src/context/ClosetContext';
import { UserProfileModal } from './src/components/UserProfileModal';
import { OnboardingModal } from './src/components/OnboardingModal';
import { SettingsModal } from './src/components/ui/SettingsModal';
import { apiClient } from './src/services/api';
function Probe() {
  const [open, setOpen] = React.useState(false);
  const [studio, setStudio] = React.useState(false);
  const [panel, setPanel] = React.useState('');
  const auth = useAuth();
  const {profile, closet, addClosetItem, updateClosetItem, deleteClosetItem} = useCloset();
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
  if (studio) return <>
    <button data-testid="exit" onClick={() => setStudio(false)}>Exit test studio</button>
    <AppStudio activeTab={studio === 'saved' ? 'saved' : 'closet'} onOpenAddPiece={() => {}} onOpenProfile={() => {}} />
  </>;
  return <>
    <button onClick={() => setPanel('intro')}>Test onboarding</button>
    <button onClick={() => setPanel('profile')}>Test profile</button>
    <UserProfileModal isOpen={panel === 'profile'} onClose={() => setPanel('')} />
    <OnboardingModal isOpen={panel === 'intro'} onClose={() => setPanel('')} />
    <button onClick={() => setStudio(true)}>Test studio</button><button onClick={add}>Add sample</button>
    <button onClick={() => updateClosetItem(closet[0].id, {name:'Edited tee'})}>Rename sample</button>
    <button onClick={() => updateClosetItem(closet[0].id, {name:'My tee'})}>Another edit</button>
    <button onClick={() => deleteClosetItem(closet[0].id)}>Remove sample</button>
    <span data-testid="count">{closet.length}</span>
    {closet.map(i => <img alt={i.name} key={i.id} src={i.imageUrl} />)}
    <span data-testid="profile-name">{profile.name}</span>
    <button onClick={async () => {
      await apiClient.post('/outfits', {name:'Test combination', style:'other', status:'saved', occasion:'casual',
        clothingItemIds:[closet[0].id.slice(8)]});
      setStudio('saved');
    }}>Seed look</button>
    <button onClick={() => setStudio('saved')}>Test saved</button>
    <button onClick={() => setOpen(true)}>Open settings</button>
    <SettingsModal isOpen={open} onClose={() => setOpen(false)} /></>;
}
createRoot(document.getElementById('root')).render(
  <ThemeProvider><AuthProvider><ClosetProvider><BrowserRouter><Probe /></BrowserRouter></ClosetProvider></AuthProvider></ThemeProvider>);
''')

def check_profile(page):
    page.set_viewport_size({'width': 360, 'height': 740})
    page.get_by_role('button', name='Test onboarding').click()
    name = page.locator('#onboarding-name')
    name.fill('   ')
    advance = page.get_by_role('button', name='Continue to Measurements')
    advance.click()
    expect(name).to_be_focused()
    expect(name).to_have_attribute('aria-invalid', 'true')
    name.fill('  Sample Weaver  ')
    advance.click()
    expect(page.get_by_role('dialog', name='Silhouette & Fit Proportions')).to_be_visible()
    expect(page.locator('#onboarding-height')).to_be_visible()
    page.get_by_role('button', name='Close onboarding modal').click()
    profile = page.get_by_role('button', name='Test profile')
    profile.click()
    field = page.locator('#profile-name-input')
    expect(field).to_have_value('Sample Weaver')
    field.fill('   ')
    save = page.get_by_role('button', name='Save Style Preferences')
    save.click()
    expect(field).to_be_focused()
    expect(field).to_have_attribute('aria-invalid', 'true')
    field.fill('  Updated Weaver  ')
    save.click()
    expect(field).to_be_hidden()
    profile.click()
    expect(field).to_have_value('Updated Weaver')
    page.get_by_role('button', name='Close modal', exact=True).click()
    print('Onboarding and profile validation and reopening verified at 360px')


def check_closet(page):
    page.get_by_role('button', name='Test studio').click()
    controls = page.get_by_role('group', name='Closet filters')
    search = controls.get_by_label('Search garments in closet')
    levels = controls.get_by_label('Filter by formality tier')
    sort = controls.get_by_label('Sort wardrobe garments')
    expect(search).to_be_visible(timeout=15000)
    for width in [360, 768, 1366]:
        page.set_viewport_size({'width': width, 'height': 820})
        for field in [search, levels, sort]:
            box = field.bounding_box()
            assert box and box['x'] >= 0 and box['x'] + box['width'] <= width + 1, (width, box)
            assert box['height'] >= 40, (width, box)
        search.fill('SAMPLE   black')
        expect(controls.get_by_role('status')).to_have_text('1 of 1 piece')
        levels.select_option('5')
        expect(page.get_by_text('No matching pieces', exact=True)).to_be_visible()
        controls.get_by_role('button', name='Clear filters').click()
        expect(levels).to_have_value('all')
        expect(search).to_have_value('')
        search.fill('missing')
        search.press('Escape')
        expect(search).to_have_value('')
        expect(page.get_by_role('button', name='Inspect Black tee', exact=False)).to_be_visible()
    page.get_by_test_id('exit').dispatch_event('click')
    print('Studio closet controls verified at 360, 768 and 1366 pixels')


try:
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel='chrome')
        for step, action in enumerate(['Register', 'Login', 'Login', 'Login']):
            page = browser.new_page()
            page.on('pageerror', lambda error: print('Browser error', error.name, error.message[:180]))
            page.goto('http://127.0.0.1:5173/wardrobe-check.html')
            page.get_by_role('button', name=action, exact=True).click(timeout=15000)
            if action == 'Register':
                page.get_by_role('button', name='Add sample').click(timeout=12000)
                check_profile(page)
                check_closet(page)
            page.get_by_role('button', name='Open settings').click(timeout=12000)
            sync = page.get_by_role('button', name='Sync wardrobe')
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
                page.get_by_text('Test saved', exact=True).dispatch_event('click')
                page.get_by_role('button', name='Upload profile', exact=True).click()
                expect(page.get_by_text('Account profile updated.', exact=True)).to_be_visible()
                page.get_by_test_id('exit').dispatch_event('click')
                stale = page
                continue
            elif step == 1:
                expect(page.get_by_test_id('count')).to_have_text('0')
                sync.click()
                expect(page.get_by_text('0 items uploaded · 1 in account')).to_be_visible()
                expect(page.get_by_test_id('count')).to_have_text('1')
                img = page.get_by_alt_text('Black tee')
                assert '/wardrobe/images/' in img.get_attribute('src')
                expect(img).to_have_js_property('naturalWidth', 32)
                page.get_by_text('Seed look', exact=True).dispatch_event('click')
                page.get_by_role('button', name='Load profile', exact=True).click(timeout=12000)
                expect(page.get_by_text('Profile loaded.', exact=True)).to_be_visible()
                merge = page.get_by_role('button', name='Merge saved looks')
                merge.click()
                expect(page.get_by_text('0 uploaded · 1 loaded · 0 skipped')).to_be_visible()
                merge.click()
                expect(page.get_by_text('0 uploaded · 0 loaded · 0 skipped')).to_be_visible()
                page.get_by_test_id('exit').dispatch_event('click')
                expect(page.get_by_test_id('profile-name')).to_have_text('Updated Weaver')
                print('Account profile and repeated saved look merge verified in Chrome')
                page.get_by_text('Rename sample').dispatch_event('click')
                expect(page.get_by_alt_text('Edited tee')).to_have_count(1)
                sync.click()
                expect(page.get_by_text('1 edited', exact=False)).to_be_visible()
                stale.get_by_text('Another edit').dispatch_event('click')
                expect(stale.get_by_alt_text('My tee')).to_have_count(1)
                stale.get_by_role('button', name='Sync wardrobe').click()
                expect(stale.get_by_text('Account changed elsewhere', exact=False)).to_be_visible()
                expect(stale.get_by_alt_text('My tee (local copy)', exact=True)).to_have_count(1)
                expect(stale.get_by_alt_text('Edited tee', exact=True)).to_have_count(1)
                stale.close()
            elif step == 2:
                sync.click()
                expect(page.get_by_alt_text('Edited tee')).to_have_js_property('naturalWidth', 32)
                for approve in [False, True]:
                    page.get_by_text('Remove sample').dispatch_event('click')
                    expect(page.get_by_test_id('count')).to_have_text('0')
                    page.once('dialog', lambda dialog: dialog.accept() if approve else dialog.dismiss())
                    sync.click()
                    if approve:
                        expect(page.get_by_text('1 deleted', exact=False)).to_be_visible()
                    else:
                        expect(page.get_by_test_id('count')).to_have_text('1')
            else:
                sync.click()
                expect(page.get_by_text('0 items uploaded · 0 in account')).to_be_visible()
                expect(page.get_by_test_id('count')).to_have_text('0')
            page.close()
        browser.close()
        print('Browser wardrobe sync, opt-in JPEG and cross-session edits and deletions verified')
finally:
    client.unlink(missing_ok=True)
    fixture.unlink(missing_ok=True)
