// ---------------------------------------------------------------------------
// Creature
// ---------------------------------------------------------------------------

export type CreatureType = 'pc' | 'monster';

export interface Creature {
  id: number;
  creature_type: CreatureType;
  name: string;
  max_hp: number;
  ac: number;
  speed: number;
  strength: number;
  dexterity: number;
  constitution: number;
  intelligence: number;
  wisdom: number;
  charisma: number;
  proficiency_bonus: number;
  saving_throw_proficiencies: string[];
  skill_proficiencies: Record<string, string>;
  reactions: Record<string, unknown>[];
  bonus_actions: Record<string, unknown>[];
  condition_immunities: string[];
  damage_resistances: string[];
  damage_immunities: string[];
  damage_vulnerabilities: string[];
  senses: Record<string, unknown>;
  languages: string[];

  // PC fields
  pc_class?: string;
  pc_subclass?: string;
  level?: number;
  race?: string;
  background?: string;
  alignment?: string;
  personality_traits?: string;
  ideals?: string;
  bonds?: string;
  flaws?: string;
  spell_slots?: Record<string, { max: number; current: number }>;
  spell_list?: Record<string, unknown>[];
  equipment?: Record<string, unknown>[];
  class_features?: Record<string, unknown>[];
  inspiration?: boolean;
  exhaustion_level?: number;

  // Monster fields
  challenge_rating?: string;
  experience_points?: number;
  creature_size?: string;
  creature_subtype?: string;
  hit_dice?: string;
  actions?: Record<string, unknown>[];
  legendary_actions?: Record<string, unknown>;
  traits?: Record<string, unknown>[];
}

export type PCCreate = Omit<Creature, 'id'> & { creature_type: 'pc' };
export type MonsterCreate = Omit<Creature, 'id'> & { creature_type: 'monster' };

// ---------------------------------------------------------------------------
// Spell
// ---------------------------------------------------------------------------

export interface Spell {
  id: number;
  name: string;
  level: number;
  school: string;
  concentration: boolean;
}

// ---------------------------------------------------------------------------
// Map
// ---------------------------------------------------------------------------

export interface MapObject {
  id: number;
  map_id: number;
  label?: string;
  x: number;
  y: number;
  cell_width: number;
  cell_height: number;
  blocks_movement: boolean;
  is_difficult_terrain: boolean;
}

export interface TerrainCell {
  id: number;
  map_id: number;
  x: number;
  y: number;
  is_difficult_terrain: boolean;
}

export interface GameMap {
  id: number;
  name: string;
  width: number;
  height: number;
  objects: MapObject[];
  terrain_cells: TerrainCell[];
}

export interface MapCreate {
  name: string;
  width: number;
  height: number;
  objects: Omit<MapObject, 'id' | 'map_id'>[];
  terrain_cells: Omit<TerrainCell, 'id' | 'map_id'>[];
}

// ---------------------------------------------------------------------------
// Encounter
// ---------------------------------------------------------------------------

export interface EncounterCreature {
  id: number;
  encounter_id: number;
  creature_id: number;
  start_x: number;
  start_y: number;
  team?: string;
}

export interface Encounter {
  id: number;
  name: string;
  description?: string | null;
  map_id: number;
  created_at: string;
  creature_placements: EncounterCreature[];
}

export interface EncounterCreate {
  name: string;
  description?: string | null;
  map_id: number;
  creature_placements: Omit<EncounterCreature, 'id' | 'encounter_id'>[];
}

// ---------------------------------------------------------------------------
// Combat Run
// ---------------------------------------------------------------------------

export type RunStatus = 'pending' | 'running' | 'complete';

export interface CombatEvent {
  id: number;
  run_id: number;
  sequence: number;
  round_number: number;
  turn_order?: number;
  actor_id?: number;
  actor_name?: string;
  event_type: string;
  description: string;
  details?: Record<string, unknown>;
}

export interface CombatRun {
  id: number;
  encounter_id: number;
  seed?: number;
  difficulty: number;
  status: RunStatus;
  created_at: string;
  completed_at?: string;
  initial_state?: Record<string, unknown>;
  events: CombatEvent[];
}

export interface CombatRunCreate {
  encounter_id: number;
  seed?: number;
  difficulty: number;
}
