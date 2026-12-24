/** Vertrag mit `portal.abfragen.startseite`. */
export interface HomeStats {
  gesamt: number;
  in_bearbeitung: number;
  abstimmung: number;
  abgeschlossen: number;
  entschieden: number;
}

export interface PublicRequest {
  id: number;
  title: string;
  description: string;
  icon: string;
  categoryLabel: string;
  statusLabel: string;
  statusClass: string;
  location: string;
  commentCount: number;
  votingActive: boolean;
  voteCount: number;
  createdAt: string;
  imageUrl: string | null;
  detailPath: string;
}

/** Laufender Vorgang auf der Karte der Startseite. */
export interface RunningCase {
  id: number;
  title: string;
  reference: string;
  icon: string;
  location: string;
  district: string;
  point: [longitude: number, latitude: number] | null;
  department: string;
  statusLabel: string;
  statusClass: string;
  currentStep: number;
  deadline: string | null;
  voting: { approval: number; votes: number } | null;
  detailPath: string;
}

/** Abgeschlossenes Anliegen, an dem die Startseite den Ablauf erzählt. */
export interface Story {
  id: number;
  title: string;
  description: string;
  reference: string;
  location: string;
  district: string;
  point: [longitude: number, latitude: number];
  department: string;
  votes: number;
  approval: number;
  result: string;
  reason: string;
  measures: string;
  daysToDecision: number;
  /** Je Schritt, wann er abgeschlossen war. */
  steps: { date: string; day: number }[];
  detailPath: string;
}

export interface ProcessStep {
  number: number;
  name: string;
  text: string;
  days: number;
}

export interface HomePageData {
  stats: HomeStats;
  daysToDecision: number | null;
  cases: RunningCase[];
  story: Story | null;
  process: ProcessStep[];
  requests: PublicRequest[];
  authenticated: boolean;
  iconSprite: string;
  cityModel: string;
  links: {
    lights: string;
    createRequest: string;
    requestList: string;
    /** Fallakte mit `0` anstelle der Nummer. */
    request: string;
    map: string;
    registerCitizen: string;
    registerOfficial: string;
  };
}
