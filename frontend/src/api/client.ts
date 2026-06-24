import axios from 'axios';
import type {
  CombatRun,
  CombatRunCreate,
  Creature,
  Encounter,
  EncounterCreate,
  GameMap,
  MapCreate,
  MonsterCreate,
  PCCreate,
  Spell,
} from './types';

const api = axios.create({ baseURL: '/api' });

// ---------------------------------------------------------------------------
// Creatures
// ---------------------------------------------------------------------------

export const getCreatures = (type?: 'pc' | 'monster') =>
  api.get<Creature[]>('/creatures', { params: type ? { creature_type: type } : {} }).then(r => r.data);

export const getCreature = (id: number) =>
  api.get<Creature>(`/creatures/${id}`).then(r => r.data);

export const createPC = (data: Omit<PCCreate, 'id'>) =>
  api.post<Creature>('/creatures/pc', data).then(r => r.data);

export const updatePC = (id: number, data: Omit<PCCreate, 'id'>) =>
  api.put<Creature>(`/creatures/pc/${id}`, data).then(r => r.data);

export const createMonster = (data: Omit<MonsterCreate, 'id'>) =>
  api.post<Creature>('/creatures/monster', data).then(r => r.data);

export const updateMonster = (id: number, data: Omit<MonsterCreate, 'id'>) =>
  api.put<Creature>(`/creatures/monster/${id}`, data).then(r => r.data);

export const deleteCreature = (id: number) =>
  api.delete(`/creatures/${id}`);

// ---------------------------------------------------------------------------
// Spells
// ---------------------------------------------------------------------------

export const getSpells = () =>
  api.get<Spell[]>('/spells').then((r) => r.data);

// ---------------------------------------------------------------------------
// Maps
// ---------------------------------------------------------------------------

export const getMaps = () =>
  api.get<GameMap[]>('/maps').then(r => r.data);

export const getMap = (id: number) =>
  api.get<GameMap>(`/maps/${id}`).then(r => r.data);

export const createMap = (data: MapCreate) =>
  api.post<GameMap>('/maps', data).then(r => r.data);

export const updateMap = (id: number, data: Partial<MapCreate>) =>
  api.put<GameMap>(`/maps/${id}`, data).then(r => r.data);

export const deleteMap = (id: number) =>
  api.delete(`/maps/${id}`);

// ---------------------------------------------------------------------------
// Encounters
// ---------------------------------------------------------------------------

export const getEncounters = () =>
  api.get<Encounter[]>('/encounters').then(r => r.data);

export const getEncounter = (id: number) =>
  api.get<Encounter>(`/encounters/${id}`).then(r => r.data);

export const createEncounter = (data: EncounterCreate) =>
  api.post<Encounter>('/encounters', data).then(r => r.data);

export const updateEncounter = (id: number, data: Partial<EncounterCreate>) =>
  api.put<Encounter>(`/encounters/${id}`, data).then(r => r.data);

export const deleteEncounter = (id: number) =>
  api.delete(`/encounters/${id}`);

// ---------------------------------------------------------------------------
// Combat Runs
// ---------------------------------------------------------------------------

export const createRun = (data: CombatRunCreate) =>
  api.post<CombatRun>('/runs', data).then(r => r.data);

export const getRun = (id: number) =>
  api.get<CombatRun>(`/runs/${id}`).then(r => r.data);

export const getRunsForEncounter = (encounterId: number) =>
  api.get<CombatRun[]>(`/encounters/${encounterId}/runs`).then(r => r.data);
