import './schriften.css';
import { starteBenachrichtigungen } from './benachrichtigungen';
import { starteBalken, starteEinblenden } from './darstellung';
import { starteDateiauswahl } from './formulare';
import { starteLinkKopieren, starteMenues, starteMeldungen } from './navigation';

starteMenues();
starteMeldungen();
starteLinkKopieren();
starteDateiauswahl();
starteBalken();
starteEinblenden();
starteBenachrichtigungen();
