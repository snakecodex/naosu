// Punkt wejścia frontendu: tylko podpięcie modułów. Ekrany powstają w SF-08 do SF-10.
import * as api from "./api.js";

// Do prób w konsoli przeglądarki, np. await naosu.api.listTickets()
window.naosu = { api };
