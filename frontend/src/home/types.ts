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

export interface HomePageData {
  stats: HomeStats;
  requests: PublicRequest[];
  authenticated: boolean;
  links: {
    createRequest: string;
    requestList: string;
    registerCitizen: string;
    registerOfficial: string;
  };
}
