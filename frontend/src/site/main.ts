import './schriften.css';
import { starteBenachrichtigungen } from './benachrichtigungen';
import { starteBalken, starteEinblenden } from './darstellung';
import { starteEingaben } from './eingaben';
import { starteDateiauswahl } from './formulare';
import { starteLinkKopieren, starteMenues, starteMeldungen } from './navigation';

starteMenues();
starteMeldungen();
starteLinkKopieren();
starteEingaben();
starteDateiauswahl();
starteBalken();
starteEinblenden();
starteBenachrichtigungen();
