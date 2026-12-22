import { useEffect, useRef, useState } from 'react';
import { useCloset, type ClosetItem } from '../context/ClosetContext';
import { apiClient, isApiError } from '../services/api';
import { getSessionEpoch } from '../services/authSession';
import type { SavedLook } from '../types/domain';
import { buildSavedLookFromEnsemble } from '../utils/savedLooksStorage';
import type { OutfitSlotItem } from './ui/AvatarOutfitCanvas';

type Profile = {userId: string; displayName?: string; preferredColors?: string[]};
type Row = {userId: string; _id: string; name: string; clothingItemIds: string[]; status: string; occasion: string};
type Result<T> = {success: boolean; data: T};
type Props = {owner: string; looks: SavedLook[]; add: (incoming: SavedLook[]) => void};
const key = (name: string, ids: string[]) => [...ids].sort().join(',') + ':' + name.trim().toLowerCase();

function piece(item: ClosetItem): OutfitSlotItem {
  const slot = item.category === 'tops' ? 'top' : item.category === 'bottoms' ? 'bottom' :
    item.category === 'footwear' || item.category === 'outerwear' ? item.category : 'accessory';
  return {slot, slotLabel: slot, status: 'owned', name: item.name, category: item.category,
    closetItemId: item.id, color: item.color, imageUrl: item.imageUrl};
}

export default function AccountTransfer({owner, looks, add}: Props) {
  const {closet, profile, updateProfile} = useCloset();
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState('');
  const active = useRef(false);
  useEffect(() => { active.current = true; return () => { active.current = false; }; }, []);

  async function transfer(action: 'load' | 'upload' | 'merge') {
    const epoch = getSessionEpoch();
    const guard = (id = owner) => {
      if (!active.current || epoch !== getSessionEpoch() || id !== owner) throw Error('Changed account');
    };
    setBusy(true);
    setMessage('Working…');
    try {
      if (action === 'load') {
        const result = await apiClient.get<Result<Profile>>('/profile');
        guard(result.data.userId);
        if (!result.success) throw Error('Invalid profile');
        updateProfile({name: result.data.displayName ?? profile.name,
          palettePreferences: result.data.preferredColors ?? profile.palettePreferences});
        setMessage('Profile loaded.');
        return;
      }
      if (action === 'upload') {
        const body = {displayName: profile.name.trim(), preferredColors: profile.palettePreferences};
        if (body.displayName.length < 2 || body.displayName.length > 100) {
          setMessage('Set a profile name of 2 to 100 characters first.');
          return;
        }
        let result: Result<Profile>;
        try {
          result = await apiClient.patch<Result<Profile>>('/profile', body);
        } catch (error) {
          guard();
          if (!isApiError(error) || error.statusCode !== 404) throw error;
          result = await apiClient.post<Result<Profile>>('/profile', body);
        }
        guard(result.data.userId);
        if (!result.success) throw Error('Profile save failed');
        setMessage('Account profile updated.');
        return;
      }
      const items = new Map(closet.filter(i => !i.isArchived && /^account_[a-f0-9]{24}$/i.test(i.id))
        .map(i => [i.id.slice(8), i]));
      const pending = new Map<string, {name: string; clothingItemIds: string[]; occasion: string}>();
      let skipped = 0;
      for (const look of looks) {
        const ids = [...new Set(look.garmentIds)].map(id => id.replace(/^account_/, ''));
        const name = look.title.trim();
        if (!ids.length || name.length < 2 || name.length > 100 || ids.some(id => !items.has(id)) ||
            look.slots?.some(slot => slot.status === 'missing')) {
          skipped++;
          continue;
        }
        const occasion = look.occasion.toLowerCase();
        pending.set(key(name, ids), {name, clothingItemIds: ids,
          occasion: ['casual','work','party','wedding','date','travel','gym','formal'].includes(occasion) ? occasion : 'other'});
      }
      const known = new Set(pending.keys());
      const incoming: SavedLook[] = [];
      for (let page = 1; ; page++) {
        guard();
        const result = await apiClient.get<Result<Row[]> & {pagination: {page: number; totalPages: number}}>(
          '/outfits', {params: {page, limit: 100, status: 'saved'}});
        guard();
        if (!result.success || result.pagination.page !== page || !Number.isInteger(result.pagination.totalPages)) throw Error('Invalid page');
        for (const row of result.data) {
          guard(row.userId);
          if (row.status !== 'saved') continue;
          const ids = row.clothingItemIds;
          const signature = key(row.name, ids);
          pending.delete(signature);
          if (known.has(signature)) continue;
          known.add(signature);
          if (!ids.length || ids.some(id => !items.has(id))) { skipped++; continue; }
          const id = 'account_' + row._id;
          if (looks.some(look => look.id === id)) continue;
          const look = buildSavedLookFromEnsemble({title: row.name, subtitle: 'Saved to your account',
            venue: '', weatherTag: '', occasion: row.occasion, closet, slots: ids.map(id => piece(items.get(id)!))});
          incoming.push({...look, id, backendOutfitId: row._id});
        }
        if (page >= result.pagination.totalPages) break;
      }
      for (const data of pending.values()) {
        guard();
        const result = await apiClient.post<Result<Row>>('/outfits', {...data, style: 'other', status: 'saved'});
        guard(result.data.userId);
        if (!result.success || result.data.status !== 'saved') throw Error('Save failed');
      }
      if (incoming.length) add(incoming);
      setMessage(pending.size + ' uploaded · ' + incoming.length + ' loaded · ' + skipped + ' skipped');
    } catch (error) {
      setMessage(action === 'load' && isApiError(error) && error.statusCode === 404 ?
        'Upload a profile first.' : 'Transfer incomplete. Check your connection and retry.');
    } finally {
      setBusy(false);
    }
  }
  return <section aria-label="Account transfers" className="mb-6 rounded-xl border border-current/20 p-4 text-sm">
    <h3 className="font-semibold">Account transfers</h3>
    <p className="my-2">Upload replaces your account name and palette. Load replaces them here. Photos and measurements are excluded.</p>
    <p>Sync wardrobe first. Merge adds saved looks both ways, skipping missing pieces and invalid titles. Local removals can return.</p>
    <div className="mt-3 flex flex-wrap gap-2">
      {(['upload','load','merge'] as const).map((action, i) => <button type="button" key={action} disabled={busy}
        className="rounded-lg border border-current/30 px-4 py-3 disabled:opacity-50" onClick={() => void transfer(action)}>
        {['Upload profile','Load profile','Merge saved looks'][i]}</button>)}
    </div>
    <p role="status" className="mt-2">{message}</p>
  </section>;
}
