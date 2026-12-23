/** Vertrag mit `portal.abfragen.startseite`. */
export interface HomeStats {
  gesamt: number;
  in_bearbeitung: number;
  abstimmung: number;
  abgeschlossen: number;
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

/** Laufender Vorgang, der auf der Startseite als Beispiel dient. */
export interface ExampleCase {
  title: string;
  reference: string;
  location: string;
  department: string;
  statusLabel: string;
  statusClass: string;
  currentStep: number;
  deadline: string | null;
  voting: { approval: number; votes: number } | null;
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
  example: ExampleCase | null;
  process: ProcessStep[];
  requests: PublicRequest[];
  authenticated: boolean;
  iconSprite: string;
  links: {
    createRequest: string;
    requestList: string;
    registerCitizen: string;
    registerOfficial: string;
  };
}
