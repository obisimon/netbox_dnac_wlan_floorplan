export interface Floor {
  id: string;
  name: string;
  siteNameHierarchy?: string;
  parentId?: string;
}

export interface Building {
  id: string;
  name: string;
  floors: Floor[];
}

export interface Site {
  id: string;
  name: string;
  buildings: Building[];
}

export interface SiteTreeResponse {
  mock: boolean;
  floors: Floor[];
  tree: Site[];
}

export interface AppConfig {
  defaultHost: string;
  defaultUsername: string;
}

export interface Credentials {
  host: string;
  username: string;
  password: string;
}

export type ApMode = 'deployed' | 'planned' | 'both';
export type Scope = 'floor' | 'building' | 'site';

export interface GenerateRequest extends Credentials {
  scope: Scope;
  floorId: string;
  buildingId: string;
  siteId: string;
  apMode: ApMode;
  landscape: boolean;
}

export interface ReportAp {
  name: string;
  type: 'deployed' | 'planned';
  mac: string;
  model: string;
  x: number | null;
  y: number | null;
}

export interface ReportFloor {
  id: string;
  label: string;
  width: number | null;
  length: number | null;
  deployed: number;
  planned: number;
  total: number;
  hasImage: boolean;
  image: string;
  aps: ReportAp[];
}

export interface PrintReport {
  title: string;
  landscape: boolean;
  generatedAt: string;
  floors: ReportFloor[];
}
