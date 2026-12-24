import './schriften.css';
import { starteBenachrichtigungen } from './benachrichtigungen';
import { starteBalken, starteEinblenden } from './darstellung';
import { starteEingaben } from './eingaben';
import { starteDateiauswahl } from './formulare';
import { starteLinkKopieren, starteMenues, starteMeldungen } from './navigation';
import { starteSchnellsuche } from './schnellsuche';
import { starteSeitenwechsel } from './seitenwechsel';

starteMenues();
starteMeldungen();
starteLinkKopieren();
starteEingaben();
starteSchnellsuche();
starteSeitenwechsel();
starteDateiauswahl();
starteBalken();
starteEinblenden();
starteBenachrichtigungen();
