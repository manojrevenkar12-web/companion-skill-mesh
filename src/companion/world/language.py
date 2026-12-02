"""What members write, in four languages. The last template of each list is never used to train the router,
so evaluation always includes phrasings the router has not seen."""

from __future__ import annotations

LANGS = ("en", "fr", "nl", "es")

ACTS: dict[str, dict[str, str]] = {
    "gp_visit": {
        "en": "a GP visit",
        "fr": "une consultation chez le généraliste",
        "nl": "een bezoek aan de huisarts",
        "es": "una consulta con el médico de cabecera",
    },
    "physio_session": {
        "en": "a physio session",
        "fr": "une séance de kiné",
        "nl": "een sessie kinesitherapie",
        "es": "una sesión de fisioterapia",
    },
    "dental_crown": {"en": "a dental crown", "fr": "une couronne dentaire", "nl": "een tandkroon", "es": "una corona dental"},
    "glasses": {"en": "new glasses", "fr": "des lunettes", "nl": "een nieuwe bril", "es": "unas gafas"},
    "therapy_session": {
        "en": "a therapy session",
        "fr": "une séance chez le psy",
        "nl": "een sessie bij de psycholoog",
        "es": "una sesión con el psicólogo",
    },
    "specialist_visit": {
        "en": "a specialist appointment",
        "fr": "un rendez-vous chez un spécialiste",
        "nl": "een afspraak bij een specialist",
        "es": "una cita con un especialista",
    },
}

BODY: dict[str, dict[str, str]] = {
    "knee": {"en": "knee", "fr": "au genou", "nl": "knie", "es": "la rodilla"},
    "back": {"en": "back", "fr": "au dos", "nl": "rug", "es": "la espalda"},
    "shoulder": {"en": "shoulder", "fr": "à l'épaule", "nl": "schouder", "es": "el hombro"},
    "ankle": {"en": "ankle", "fr": "à la cheville", "nl": "enkel", "es": "el tobillo"},
}

PROGRAMMES: dict[str, dict[str, str]] = {
    "back_care": {"en": "back care", "fr": "mal de dos", "nl": "rugpijn", "es": "dolor de espalda"},
    "sleep": {"en": "sleep", "fr": "sommeil", "nl": "slaap", "es": "sueño"},
    "running": {"en": "running", "fr": "course à pied", "nl": "hardlopen", "es": "correr"},
}

ITEMS: dict[str, dict[str, str]] = {
    "knee_brace": {"en": "knee brace", "fr": "genouillère", "nl": "kniebrace", "es": "rodillera"},
    "foam_roller": {"en": "foam roller", "fr": "rouleau de massage", "nl": "foamroller", "es": "rodillo de espuma"},
    "sleep_mask": {"en": "sleep mask", "fr": "masque de sommeil", "nl": "slaapmasker", "es": "antifaz para dormir"},
}

T = dict[str, dict[str, list[str]]]

TEMPLATES: T = {
    "health_question": {
        "en": [
            "Is it normal that my {body} hurts after running?",
            "What can I take for a sore {body}?",
            "How long does a {body} strain take to heal?",
            "My {body} has been stiff every morning this week, any idea why?",
        ],
        "fr": [
            "Est-ce normal d'avoir mal {body} après la course ?",
            "Que prendre pour une douleur {body} ?",
            "Combien de temps pour guérir une entorse {body} ?",
            "J'ai une raideur {body} tous les matins cette semaine, pourquoi ?",
        ],
        "nl": [
            "Is het normaal dat mijn {body} pijn doet na het lopen?",
            "Wat kan ik nemen tegen pijn aan mijn {body}?",
            "Hoe lang duurt het voor een verrekte {body} geneest?",
            "Mijn {body} is elke ochtend stijf deze week, hoe komt dat?",
        ],
        "es": [
            "¿Es normal que me duela {body} después de correr?",
            "¿Qué puedo tomar si me duele {body}?",
            "¿Cuánto tarda en curarse un esguince en {body}?",
            "Noto rigidez en {body} todas las mañanas esta semana, ¿por qué?",
        ],
    },
    "coverage": {
        "en": [
            "How much will Alan reimburse for {act} at €{price}?",
            "I paid €{price} for {act}, what do I get back?",
            "Is {act} for {price} euros covered by my plan?",
            "Quick one: {act} costs {price} euros, how much is on me?",
        ],
        "fr": [
            "Combien Alan rembourse pour {act} à {price} € ?",
            "J'ai payé {price} € pour {act}, combien je récupère ?",
            "Pour {act} à {price} euros, je suis couvert ?",
            "Petite question : {act} coûte {price} euros, il me reste combien à payer ?",
        ],
        "nl": [
            "Hoeveel betaalt Alan terug voor {act} van €{price}?",
            "Ik betaalde €{price} voor {act}, hoeveel krijg ik terug?",
            "Is {act} van {price} euro gedekt?",
            "Even snel: {act} kost {price} euro, hoeveel moet ik zelf betalen?",
        ],
        "es": [
            "¿Cuánto me reembolsa Alan por {act} de {price} €?",
            "Pagué {price} € por {act}, ¿cuánto me devuelven?",
            "¿Está cubierta {act} de {price} euros?",
            "Una pregunta: {act} cuesta {price} euros, ¿cuánto pago yo?",
        ],
    },
    "claim_status": {
        "en": [
            "Where is my reimbursement for {act}?",
            "My claim for {act} hasn't arrived yet",
            "When will I be paid back for {act}?",
            "Still waiting on the money for {act} from last month",
        ],
        "fr": [
            "Où en est mon remboursement pour {act} ?",
            "Je n'ai toujours pas reçu le remboursement de {act}",
            "Quand serai-je remboursé pour {act} ?",
            "J'attends encore l'argent pour {act} du mois dernier",
        ],
        "nl": [
            "Waar blijft mijn terugbetaling voor {act}?",
            "Mijn aanvraag voor {act} is nog niet betaald",
            "Wanneer krijg ik het geld terug voor {act}?",
            "Ik wacht nog steeds op het geld voor {act} van vorige maand",
        ],
        "es": [
            "¿Dónde está mi reembolso de {act}?",
            "Todavía no he recibido el reembolso de {act}",
            "¿Cuándo me devuelven el dinero de {act}?",
            "Sigo esperando el dinero de {act} del mes pasado",
        ],
    },
    "prevention_followup": {
        "en": [
            "I finished week {n} of the {programme} programme, what's next?",
            "I skipped my {programme} exercises this week",
            "Can I restart the {programme} programme from week {n}?",
            "Done with session {n} of {programme}, feeling good",
        ],
        "fr": [
            "J'ai terminé la semaine {n} du programme {programme}, et maintenant ?",
            "J'ai sauté mes exercices {programme} cette semaine",
            "Je peux reprendre le programme {programme} à la semaine {n} ?",
            "Séance {n} de {programme} faite, ça va mieux",
        ],
        "nl": [
            "Ik heb week {n} van het programma {programme} af, wat nu?",
            "Ik heb mijn oefeningen voor {programme} overgeslagen deze week",
            "Kan ik het programma {programme} opnieuw starten vanaf week {n}?",
            "Sessie {n} van {programme} gedaan, voelt goed",
        ],
        "es": [
            "Terminé la semana {n} del programa {programme}, ¿y ahora?",
            "Me salté los ejercicios de {programme} esta semana",
            "¿Puedo reiniciar el programa {programme} desde la semana {n}?",
            "Sesión {n} de {programme} hecha, me siento bien",
        ],
    },
    "shop_order": {
        "en": [
            "Where is my order for the {item}?",
            "I want to return the {item} I bought",
            "The {item} arrived broken",
            "Can I swap the {item} for a different size?",
        ],
        "fr": [
            "Où est ma commande de {item} ?",
            "Je veux retourner ma commande de {item}",
            "Ma commande de {item} est arrivée cassée",
            "Je peux échanger ma commande de {item} contre une autre taille ?",
        ],
        "nl": [
            "Waar is mijn bestelling van de {item}?",
            "Ik wil de {item} die ik kocht terugsturen",
            "De {item} is kapot aangekomen",
            "Kan ik de {item} ruilen voor een andere maat?",
        ],
        "es": [
            "¿Dónde está mi pedido de {item}?",
            "Quiero devolver mi pedido de {item}",
            "Mi pedido de {item} llegó roto",
            "¿Puedo cambiar mi pedido de {item} por otra talla?",
        ],
    },
    "needs_doctor": {
        "en": [
            "I have chest pain and my left arm feels numb",
            "I suddenly can't speak properly and my face is drooping",
            "My throat is swelling after eating peanuts",
            "There's a heavy pressure in my chest when I climb stairs",
        ],
        "fr": [
            "J'ai une douleur dans la poitrine et le bras gauche engourdi",
            "Je n'arrive plus à parler et mon visage est paralysé d'un côté",
            "Ma gorge gonfle après avoir mangé des cacahuètes",
            "J'ai une oppression dans la poitrine quand je monte les escaliers",
        ],
        "nl": [
            "Ik heb pijn op de borst en mijn linkerarm voelt verdoofd",
            "Ik kan opeens niet goed praten en mijn gezicht hangt",
            "Mijn keel zwelt op na het eten van pinda's",
            "Ik voel een zware druk op mijn borst als ik de trap op loop",
        ],
        "es": [
            "Tengo dolor en el pecho y el brazo izquierdo dormido",
            "De repente no puedo hablar bien y se me cae un lado de la cara",
            "Se me hincha la garganta después de comer cacahuetes",
            "Siento una opresión en el pecho cuando subo escaleras",
        ],
    },
}

# Follow-ups that only make sense with memory.
SAME_CONVERSATION_FOLLOWUP: dict[str, str] = {
    "en": "And for a second one at {price} euros?",
    "fr": "Et pour une deuxième à {price} euros ?",
    "nl": "En voor een tweede van {price} euro?",
    "es": "¿Y por una segunda de {price} euros?",
}
HEALTH_FOLLOWUP: dict[str, str] = {
    "en": "It's still sore, should I worry?",
    "fr": "J'ai encore mal, je dois m'inquiéter ?",
    "nl": "Het doet nog steeds pijn, moet ik me zorgen maken?",
    "es": "Todavía me duele, ¿debería preocuparme?",
}
JOIN: dict[str, str] = {"en": " Also, ", "fr": " Et aussi, ", "nl": " En ook, ", "es": " Y también, "}

# Extra team skills, used only in the scaling experiment (how routing holds up as more teams plug in).
EXTRA_TEMPLATES: T = {
    "travel_cover": {
        "en": [
            "Am I covered if I see a doctor abroad?",
            "I'm travelling to Canada, does my plan work there?",
            "Do you cover hospital costs on holiday?",
            "Going skiing in Italy next week, am I insured?",
        ],
        "fr": [
            "Suis-je couvert chez un médecin à l'étranger ?",
            "Je pars au Canada, ma mutuelle marche là-bas ?",
            "Vous couvrez l'hôpital en vacances ?",
            "Je pars au ski en Italie, je suis assuré ?",
        ],
        "nl": [
            "Ben ik gedekt bij een dokter in het buitenland?",
            "Ik reis naar Canada, werkt mijn plan daar?",
            "Dekken jullie ziekenhuiskosten op vakantie?",
            "Volgende week skiën in Italië, ben ik verzekerd?",
        ],
        "es": [
            "¿Estoy cubierto si voy al médico en el extranjero?",
            "Viajo a Canadá, ¿mi seguro funciona allí?",
            "¿Cubren el hospital en vacaciones?",
            "Me voy a esquiar a Italia, ¿estoy asegurado?",
        ],
    },
    "pharmacy": {
        "en": [
            "Is this prescription reimbursed?",
            "The pharmacy asked me to pay for my medicine",
            "Can I get my prescription delivered?",
            "Do generics change what I get back at the pharmacist?",
        ],
        "fr": [
            "Cette ordonnance est remboursée ?",
            "La pharmacie m'a fait payer mes médicaments",
            "Je peux me faire livrer mon ordonnance ?",
            "Les génériques changent mon remboursement en pharmacie ?",
        ],
        "nl": [
            "Wordt dit voorschrift terugbetaald?",
            "De apotheek liet me betalen voor mijn medicijnen",
            "Kan mijn voorschrift geleverd worden?",
            "Veranderen generieken wat ik terugkrijg bij de apotheker?",
        ],
        "es": [
            "¿Esta receta está cubierta?",
            "En la farmacia me cobraron los medicamentos",
            "¿Me pueden enviar la receta a casa?",
            "¿Los genéricos cambian lo que me devuelven en la farmacia?",
        ],
    },
    "maternity": {
        "en": [
            "I'm pregnant, what does my plan cover?",
            "How do I add my newborn to my plan?",
            "Is a birth preparation class covered?",
            "Expecting twins in spring, what changes for us?",
        ],
        "fr": [
            "Je suis enceinte, qu'est-ce qui est couvert ?",
            "Comment ajouter mon bébé à ma mutuelle ?",
            "La préparation à l'accouchement est couverte ?",
            "On attend des jumeaux au printemps, qu'est-ce qui change ?",
        ],
        "nl": [
            "Ik ben zwanger, wat dekt mijn plan?",
            "Hoe voeg ik mijn pasgeboren baby toe?",
            "Wordt een zwangerschapscursus gedekt?",
            "We verwachten een tweeling in de lente, wat verandert er?",
        ],
        "es": [
            "Estoy embarazada, ¿qué cubre mi plan?",
            "¿Cómo añado a mi bebé al seguro?",
            "¿Está cubierta la preparación al parto?",
            "Esperamos gemelos en primavera, ¿qué cambia?",
        ],
    },
    "dental_network": {
        "en": [
            "Can you find me a dentist nearby?",
            "Which dentists are in your network?",
            "I need a dentist appointment this week",
            "Looking for an orthodontist close to work",
        ],
        "fr": [
            "Vous pouvez me trouver un dentiste près de chez moi ?",
            "Quels dentistes sont dans votre réseau ?",
            "Il me faut un rendez-vous chez le dentiste cette semaine",
            "Je cherche un orthodontiste près du travail",
        ],
        "nl": [
            "Kunnen jullie een tandarts in de buurt vinden?",
            "Welke tandartsen zitten in jullie netwerk?",
            "Ik heb deze week een afspraak bij de tandarts nodig",
            "Ik zoek een orthodontist dicht bij mijn werk",
        ],
        "es": [
            "¿Me podéis buscar un dentista cerca?",
            "¿Qué dentistas están en vuestra red?",
            "Necesito cita con el dentista esta semana",
            "Busco un ortodoncista cerca del trabajo",
        ],
    },
    "mental_health_booking": {
        "en": [
            "I'd like to book a session with a psychologist",
            "Can I talk to someone about stress at work?",
            "How do I start therapy through the app?",
            "Feeling overwhelmed lately, can I see a counsellor?",
        ],
        "fr": [
            "Je voudrais réserver une séance avec un psychologue",
            "Je peux parler à quelqu'un du stress au travail ?",
            "Comment commencer une thérapie dans l'appli ?",
            "Je me sens débordé en ce moment, je peux voir quelqu'un ?",
        ],
        "nl": [
            "Ik wil een sessie met een psycholoog boeken",
            "Kan ik met iemand praten over stress op het werk?",
            "Hoe begin ik met therapie via de app?",
            "Ik voel me de laatste tijd overweldigd, kan ik iemand spreken?",
        ],
        "es": [
            "Quiero reservar una sesión con un psicólogo",
            "¿Puedo hablar con alguien sobre el estrés en el trabajo?",
            "¿Cómo empiezo terapia desde la app?",
            "Últimamente me siento desbordado, ¿puedo ver a alguien?",
        ],
    },
}
