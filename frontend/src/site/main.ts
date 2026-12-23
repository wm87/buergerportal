import './schriften.css';
import { starteBenachrichtigungen } from './benachrichtigungen';
import { starteBalken, starteEinblenden } from './darstellung';
import { starteAutosubmit, starteDateiauswahl } from './formulare';
import { starteLinkKopieren, starteMenues, starteMeldungen } from './navigation';

starteMenues();
starteMeldungen();
starteLinkKopieren();
starteAutosubmit();
starteDateiauswahl();
starteBalken();
starteEinblenden();
starteBenachrichtigungen();
