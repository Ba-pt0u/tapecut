const TEXT = {
  en: {
    files: "Tapes", settings: "Settings", scan: "Scan source folders", noFiles: "No video found. Choose source folders in the settings.",
    name: "Name", duration: "Duration", segments: "Segments", exported: "Exported", analysed: "analysed", open: "Open",
    calibrate: "Calibrate camcorder", calibrateHelp: "Pause where the date is visible, draw a box around it (leave some margin), then type the date it shows.",
    dateShown: "Date shown", profileName: "Camcorder name", validate: "Validate", cancel: "Cancel", calibrated: "Calibrated: read on {0} of {1} frames.",
    reading: "Reading…", camcorder: "Camcorder", noProfile: "not calibrated", forget: "Forget", detect: "Detect dates",
    cut: "Cut here", merge: "Merge with previous", export: "Export", retag: "Apply edits to exports", overwrite: "Detection replaces the segments, including titles and places. Continue?", retagged: "{0} clip(s) updated.",
    start: "Start", end: "End", date: "Date", title: "Title", place: "Place", skip: "Skip", search: "Search",
    undated: "no date", "unset-clock": "clock probably unset", save: "Save", saved: "Saved.",
    converted: "Converted on the fly", makeProxy: "Make a lighter proxy", useProxy: "Playing the proxy",
    sources: "Source folders", output: "Output folder", choose: "Choose…", add: "Add folder…", remove: "Remove",
    nameTemplate: "File name template", dateFormat: "Date format", profile: "Compression", compatible: "Compatible (H.264)",
    compact: "Compact (HEVC)", maximum: "Smallest (AV1)", hardware: "Hardware encoding", auto: "Automatic", none: "Off",
    deinterlace: "Deinterlace", always: "Always", never: "Never", proxyHeight: "Playback height (converted or proxy)",
    geocoding: "Look places up online (sends the typed text to OpenStreetMap)", language: "Language", here: "Use this folder", up: "Up",
    detect_job: "Detection", export_job: "Export", proxy_job: "Proxy", queued: "queued", running: "running", done: "done",
    failed: "failed", cancelled: "cancelled", noOcr: "Date detection is unavailable: the OCR extra is not installed.",
    quit: "Quit", closed: "tapecut is closed.", playbackFailed: "This video cannot be played here: make a proxy, or reload the page.",
    undo: "Undo", redo: "Redo", shortcuts: "Keyboard shortcuts", shortSeek: "Back or forward 5 s", longSeek: "Back or forward 30 s", shortSegment: "Previous or next segment",
    lessThanMinute: "about a minute left", minutesLeft: "about {0} min left",
    select: "Select", selectAll: "Select all", segmentCount: "{0} segment(s)", exportCount: "{0} of {1} exported",
    statusNew: "To analyse", statusEmpty: "No date found", statusReview: "To export", statusExported: "Exported", statusSkipped: "Nothing to export",
    overwriteBatch: "Some selected tapes already have segments. Detection replaces them, including titles and places. Continue?",
    welcome: "Getting started", welcomeFolders: "Choose the folders of your tapes and the output folder.", welcomeCalibrate: "Open a tape and show tapecut how your camcorder writes the date (once per camcorder).", welcomeExport: "Detect the dates, check the segments, then export.",
    hintCalibrate: "Start here: pause on a frame where the date is visible, then press “Calibrate camcorder”.", hintOutput: "Before exporting, choose an output folder:",
    play: "Play or pause", back: "Back 5 s", forward: "Forward 5 s", mute: "Sound", fullscreen: "Full screen",
    step1: "1. Camcorder", step2: "2. Dates", step3: "3. Export", newCamcorder: "Calibrate another", boundary: "Boundary between segments: drag, or use the arrow keys",
    noSegments: "No segment yet: calibrate the camcorder, then detect the dates. You can also cut the tape by hand.", exportedOne: "exported",
    working: "A job is running on this tape: editing is paused.",
  },
  fr: {
    files: "Cassettes", settings: "Réglages", scan: "Analyser les dossiers source", noFiles: "Aucune vidéo. Choisissez les dossiers source dans les réglages.",
    name: "Nom", duration: "Durée", segments: "Segments", exported: "Exportés", analysed: "analysée", open: "Ouvrir",
    calibrate: "Calibrer le caméscope", calibrateHelp: "Mettez en pause sur une date visible, encadrez-la (avec un peu de marge), puis tapez la date affichée.",
    dateShown: "Date affichée", profileName: "Nom du caméscope", validate: "Valider", cancel: "Annuler", calibrated: "Calibré : lu sur {0} images sur {1}.",
    reading: "Lecture…", camcorder: "Caméscope", noProfile: "non calibré", forget: "Oublier", detect: "Détecter les dates",
    cut: "Couper ici", merge: "Fusionner avec le précédent", export: "Exporter", retag: "Répercuter sur les exports", overwrite: "La détection remplace les segments, titres et lieux compris. Continuer ?", retagged: "{0} clip(s) mis à jour.",
    start: "Début", end: "Fin", date: "Date", title: "Titre", place: "Lieu", skip: "Ignorer", search: "Chercher",
    undated: "sans date", "unset-clock": "horloge sans doute non réglée", save: "Enregistrer", saved: "Enregistré.",
    converted: "Conversion à la volée", makeProxy: "Créer un proxy allégé", useProxy: "Lecture du proxy",
    sources: "Dossiers source", output: "Dossier de destination", choose: "Choisir…", add: "Ajouter un dossier…", remove: "Retirer",
    nameTemplate: "Modèle de nom de fichier", dateFormat: "Format de date", profile: "Compression", compatible: "Compatible (H.264)",
    compact: "Compact (HEVC)", maximum: "Le plus petit (AV1)", hardware: "Encodage matériel", auto: "Automatique", none: "Désactivé",
    deinterlace: "Désentrelacement", always: "Toujours", never: "Jamais", proxyHeight: "Hauteur de lecture (conversion ou proxy)",
    geocoding: "Chercher les lieux en ligne (envoie le texte saisi à OpenStreetMap)", language: "Langue", here: "Utiliser ce dossier", up: "Remonter",
    detect_job: "Détection", export_job: "Export", proxy_job: "Proxy", queued: "en attente", running: "en cours", done: "terminé",
    failed: "échec", cancelled: "annulé", noOcr: "Détection des dates indisponible : l'extra OCR n'est pas installé.",
    quit: "Quitter", closed: "tapecut est fermé.", playbackFailed: "Lecture impossible ici : créez un proxy, ou rechargez la page.",
    undo: "Annuler", redo: "Rétablir", shortcuts: "Raccourcis clavier", shortSeek: "Reculer ou avancer de 5 s", longSeek: "Reculer ou avancer de 30 s", shortSegment: "Segment précédent ou suivant",
    lessThanMinute: "environ une minute restante", minutesLeft: "environ {0} min restantes",
    select: "Sélectionner", selectAll: "Tout sélectionner", segmentCount: "{0} segment(s)", exportCount: "{0} sur {1} exporté(s)",
    statusNew: "À analyser", statusEmpty: "Aucune date trouvée", statusReview: "À exporter", statusExported: "Exportée", statusSkipped: "Rien à exporter",
    overwriteBatch: "Des cassettes sélectionnées ont déjà des segments. La détection les remplace, titres et lieux compris. Continuer ?",
    welcome: "Pour commencer", welcomeFolders: "Choisissez les dossiers de vos cassettes et le dossier de sortie.", welcomeCalibrate: "Ouvrez une cassette et montrez à tapecut comment votre caméscope écrit la date (une fois par caméscope).", welcomeExport: "Détectez les dates, vérifiez les segments, puis exportez.",
    hintCalibrate: "Commencez ici : mettez en pause sur une image où la date est visible, puis « Calibrer le caméscope ».", hintOutput: "Avant d'exporter, choisissez un dossier de sortie :",
    play: "Lecture ou pause", back: "Reculer de 5 s", forward: "Avancer de 5 s", mute: "Son", fullscreen: "Plein écran",
    step1: "1. Caméscope", step2: "2. Dates", step3: "3. Export", newCamcorder: "Calibrer un autre", boundary: "Limite entre segments : glissez, ou utilisez les flèches",
    noSegments: "Aucun segment : calibrez le caméscope puis détectez les dates. Vous pouvez aussi découper à la main.", exportedOne: "exporté",
    working: "Une tâche tourne sur cette cassette : l'édition est suspendue.",
  },
};

let lang = "en";

export function setLanguage(wanted) {
  lang = TEXT[wanted] ? wanted : navigator.language.startsWith("fr") ? "fr" : "en";
  document.documentElement.lang = lang;
  for (const node of document.querySelectorAll("[data-t]")) node.textContent = t(node.dataset.t);
}

export function t(key, ...values) {
  return values.reduce((text, value, i) => text.replace(`{${i}}`, value), TEXT[lang][key] ?? key);
}
