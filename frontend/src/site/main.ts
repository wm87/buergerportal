import './schriften.css';
import { starteBenachrichtigungen } from './benachrichtigungen';
import { starteBalken, starteEinblenden } from './darstellung';
import { starteAutosubmit, starteDateiauswahl } from './formulare';
import { starteLinkKopieren, starteMenues, starteMeldungen, starteReiter } from './navigation';

starteMenues();
starteMeldungen();
starteReiter();
starteLinkKopieren();
starteAutosubmit();
starteDateiauswahl();
starteBalken();
starteEinblenden();
starteBenachrichtigungen();
