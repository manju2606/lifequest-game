export interface ParentUser {
  id: string;
  email: string;
  created_at: string;
}

export interface Avatar {
  skin: string;
  hair: string;
  hair_colour: string;
  top: string;
  bottom: string;
  accessory: string;
}

export interface Child {
  id: string;
  nickname: string;
  age: number;
  avatar: Avatar;
  daily_limit_minutes: number;
  created_at: string;
}

export interface Location {
  id: string;
  name: string;
  kind: "building" | "portal" | "landmark" | "pickup";
  x: number;
  z: number;
  color: string;
  description: string;
  world_id: string | null;
  item: string | null;
}

export interface World {
  id: string;
  name: string;
  description: string;
  min_age: number;
  max_age: number;
}

export interface CurrentStep {
  stage_id: string;
  type: "visit" | "answer" | "collect";
  prompt: string;
  question: { prompt: string; options: string[] } | null;
  collected: number;
  needed: number | null;
  target: string | null;
}

export interface QuestState {
  id: string;
  title: string;
  world_id: string;
  difficulty: number;
  objectives: string[];
  status: "LOCKED" | "AVAILABLE" | "ACTIVE" | "COMPLETED";
  stage_index: number;
  stage_count: number;
  missing_prerequisites: string[];
  current: CurrentStep | null;
}

export interface Outcome {
  result: string;
  message: string;
  completed: boolean;
  next_prompt: string | null;
  rewards: { xp: number; stars: number } | null;
  new_achievements: string[] | null;
}

export interface Achievement {
  id: string;
  name: string;
  description: string;
  awarded_at: string;
}

export interface MasteryRow {
  skill: string;
  correct: number;
  attempted: number;
  accuracy: number | null;
}

export interface SessionStatus {
  used_seconds: number;
  limit_seconds: number;
  remaining_seconds: number;
}

export interface ChildProgress {
  adventure: { xp: number; stars: number };
  mastery: MasteryRow[];
  achievements: Achievement[];
  quests: QuestState[];
  today?: SessionStatus;
}

export interface AvatarOptions {
  skin: string[];
  hair: string[];
  hair_colour: string[];
  top: string[];
  bottom: string[];
  accessory: string[];
  presets: Record<string, Avatar>;
}
