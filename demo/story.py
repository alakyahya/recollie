"""The invented person of the example: what they work on, what they said to which agent, and what is remembered of it. Nobody real is in it.

A conversation is (days ago, hour, agent, project, title, [what the person said, what the agent answered, ...]).
"""
OWNER = 'Robin'
HOME = 'C:\\Users\\robin\\Projects\\'

PROJECTS = {
    'Moth Atlas': dict(purpose='A website that helps people name the moths at their porch light, with photos from volunteers.', state='active',
                       next_step='Let volunteers correct a wrong name without an account.', aliases=['moths']),
    'Paper Lanterns': dict(purpose='A quiet puzzle game about guiding lanterns down a river at night. Made with Godot.', state='active',
                           next_step='Test levels 9 to 12 with somebody who has never played.', aliases=['lanterns']),
    'Sourdough Club': dict(purpose='A letter with one bread recipe every second Friday, for 400 readers.', state='active',
                           next_step='Choose the photo for the rye letter and send it on Friday.'),
    'Attic Studio': dict(purpose='Turning the attic of the house into a small workroom before spring.', state='active',
                         next_step='Ask the electrician whether the cable for the heater can go through the north wall.', blocker=''),
    'Tide Table': dict(purpose='A small web page that shows when the harbour path is dry enough to walk.', state='paused', next_step='Wait for the new data of the harbour office.'),
}

TASKS = [  # project, title, status, priority, days until it is due, what blocks it
    ('Moth Atlas', 'Correct a name without an account', 'doing', 'high', 2, ''),
    ('Moth Atlas', 'Smaller photos for slow phones', 'todo', 'normal', None, ''),
    ('Moth Atlas', 'Map of sightings by month', 'done', 'normal', None, ''),
    ('Paper Lanterns', 'Try levels 9 to 12 with a new player', 'todo', 'high', 1, ''),
    ('Paper Lanterns', 'Wind that can be heard before it is felt', 'doing', 'normal', None, ''),
    ('Paper Lanterns', 'Remove the timer', 'done', 'normal', None, ''),
    ('Sourdough Club', 'Photo for the rye letter', 'todo', 'high', 1, ''),
    ('Sourdough Club', 'Answer the questions about hard crusts', 'done', 'normal', None, ''),
    ('Attic Studio', 'Order the insulation', 'blocked', 'normal', 5, 'The roof has to be measured again.'),
    ('Attic Studio', 'Draw the shelf under the slope', 'todo', 'low', None, ''),
]

PEOPLE = [('Mina', 'Paints the lanterns and the river of the game.'), ('Mr. Okafor', 'The electrician for the attic. Best reached in the morning.'),
          ('June', 'Sorts the photos that volunteers send to the Moth Atlas.')]

JOURNAL = [(0, 'Slow start, good afternoon. The river sounds right at last.', 'good'), (3, 'Too many open ends in the attic. One thing after the other.', 'tired'),
           (9, 'Forty new sightings in one night. It must have been the warm wind.', 'good')]

TALKS = [
    (0, 9, 'Claude', 'Moth Atlas', 'Correct a wrong name without an account', [
        'Volunteers should be able to correct a wrong moth name. They must not need an account for it, most of them come only once.',
        'Then a correction is a suggestion: it is shown to June, and the page changes when she accepts it. I would keep the old name in the history of the photo.',
        'Yes. June decides, always. And show the person right away that their suggestion arrived.',
        'Done: the form sits under the photo, a suggestion waits for June, and the person sees "Thank you, June will have a look". Three tests cover it. Not done yet: a limit for many suggestions from one address.',
        'Ten a day is enough as a limit.',
        'Added. The eleventh suggestion of a day gets a friendly message instead of an error.']),
    (0, 12, 'Codex', 'Paper Lanterns', 'Wind that can be heard first', [
        'In level 7 the wind comes without a warning. I want to hear it half a second before it moves the lanterns.',
        'I moved the sound to the start of the gust and delayed the force by 0.5 s. The reeds bend in the same moment as the sound, so players who cannot hear it see it.',
        'Oh, the reeds are a good idea. Do that in every level with wind.',
        'All five levels with wind use it now. The recorded test runs still finish, with the same number of moves.']),
    (0, 15, 'Claude', 'Sourdough Club', 'Shorten the rye letter', [
        'The rye letter is too long. No letter may be longer than one screen on a phone, that is why people read them.',
        'It has 610 words now; one screen is about 180. I would keep the recipe, the one mistake everybody makes with rye, and your last sentence.',
        'Good. Leave my last sentence exactly as it is.',
        'It has 176 words now. Your last sentence is untouched. The photo is still missing.']),
    (1, 10, 'Codex', 'Moth Atlas', 'Photos load slowly on phones', [
        'The list of moths takes nine seconds on my old phone. Find out why.',
        'Every photo is sent in full size, 4 MB each, and shown 160 pixels wide. With small copies the first page has 300 KB instead of 71 MB.',
        'Do it, but keep the originals. June needs them to tell similar species apart.',
        'Small copies are made when a photo arrives, and the originals stay. Measured on the slow test profile: 1.1 seconds instead of 9.']),
    (1, 16, 'Cursor', 'Attic Studio', 'Plan for the shelf under the slope', [
        'Make me a cutting list for a shelf under the roof slope. 240 cm wide, 90 cm high at the front, 40 at the back.',
        'Four boards, two sides cut at 51 degrees, and one strip for the wall. It fits on two sheets of 250 x 125 cm with a remainder of 30 cm.',
        'Use birch. And no visible screws, please.',
        'Birch plywood of 18 mm it is, with dowels on the visible side. The list is in shelf.md.']),
    (2, 11, 'Claude', 'Paper Lanterns', 'What should level 9 teach?', [
        'Level 9 feels like level 8 with more rocks. What should it teach?',
        'Up to level 8 the player pushes lanterns. Level 9 could be the first where they hold one back. One rock less, one eddy, and the last lantern has to wait.',
        'Holding back is the idea. Every level teaches exactly one new thing, never two.',
        'Then the bridge goes from level 9 to level 11. I wrote the idea of each level in one line, so that two never hide in one.']),
    (2, 18, 'Codex', 'Sourdough Club', 'Readers want more letters', [
        'Twenty readers ask for more letters. From now on the letter goes out every week.',
        'There is room in the calendar, but every week needs a new recipe. I can make a list of topics for the next eight Fridays.',
        'We do the list later, the rye comes first.',
        'Okay, the rye letter is first in line.']),
    (3, 14, 'Claude', 'Attic Studio', 'Insulation before or after the window?', [
        'Do I put in the insulation first or the window?',
        'The window first. Its frame decides where the insulation ends, and the foil has to be glued to the frame.',
        'Okay, window first. Write down that the budget is 4,200 and that it does not grow.',
        'Noted: 4,200 in all, of which 1,350 are for the window. With the offers so far 380 are left.']),
    (4, 9, 'Codex', 'Moth Atlas', 'Map of sightings by month', [
        'I want a map that shows where each moth was seen, month by month.',
        'One map with a slider for the twelve months. Places are rounded to about a kilometre, so nobody finds a private garden.',
        'Rounding is important. We never show the exact place of a sighting, people send photos from their homes.',
        'The exact place is not even sent to the page now: the server rounds it. The slider works with the keyboard, too.']),
    (5, 17, 'Copilot', 'Tide Table', 'Harbour office changes its data', [
        'The tide times are wrong since Monday. What happened?',
        'The harbour office publishes its times in UTC now, and the page still reads them as local time. That is one hour of difference.',
        'Fix it, and leave the project until they publish the new format next month.',
        'Fixed, with a test for the day the clocks change. I noted that the project waits for the new format.']),
    (6, 10, 'Claude', 'Sourdough Club', 'Questions about hard crusts', [
        'Eleven readers ask why their crust is so hard. Write one answer for all of them.',
        'Mostly it is steam: without it the crust sets too early. My draft names three causes and one thing to try first, a pot with a lid.',
        'Write to them like to a neighbour, no exclamation marks.',
        'Rewritten, 90 words, not one exclamation mark. It goes into the next letter as well.']),
    (7, 13, 'Codex', 'Paper Lanterns', 'Remove the timer', [
        'Two testers said the timer makes them nervous. Take it out completely.',
        'The timer is gone from all levels, and with it the stars for speed. The end of a level shows the river instead.',
        'Much better. This game has no timer and no score, that is decided.',
        'I took out the settings for it, too, so nobody brings it back by accident.']),
    (8, 20, 'Claude', 'Moth Atlas', 'Letter to the volunteers', [
        'Write a short letter to the volunteers. 1,000 photos, and thank June.',
        'Here is a draft with three paragraphs: the thousandth photo, what June does every evening, and one thing they can help with this month.',
        'Perfect. Send me the text only, I send it myself.',
        'Here it is as plain text. Nothing was sent.']),
    (10, 11, 'Codex', 'Moth Atlas', 'Warm night, forty sightings', [
        'Forty photos came in tonight and the page got slow. Is it the photos?',
        'No, the list asks the database once for every photo. One question for all of them is enough; the page needs 80 ms now instead of 2.4 s.',
        'Good. Add a test so that this does not come back.',
        'The test counts the questions to the database: at most three for a page.']),
    (12, 15, 'Cursor', 'Paper Lanterns', 'Colours of the night river', [
        'Mina sent the new river. Put her colours into the game without changing them.',
        'All nine colours are in one file now, and the water uses them. The lanterns glow a little less, because her blue is darker.',
        'The glow must stay as it was. Mina decides about colours, not the code.',
        'The old glow is back, with her blue behind it.']),
    (14, 9, 'Claude', 'Attic Studio', 'Compare three windows', [
        'Compare these three offers for the roof window. I care about noise more than about warmth.',
        'The second one: 37 dB instead of 32, 1,350 with fitting, six weeks. The first is 200 cheaper, and you would hear the rain.',
        'Take the second. I will call them.',
        'Then I noted: window with 37 dB, 1,350 with fitting, delivery in six weeks.']),
    (17, 16, 'Claude', 'Sourdough Club', 'When should the letter go out?', [
        'Friday morning or Friday evening for the letter?',
        'Your last eight letters: 61 percent opened it in the evening, 44 in the morning. People bake on Saturday.',
        'Then always Friday at 6 pm, every second week.',
        'Set. The next one is planned for Friday, 6 pm.']),
    (20, 10, 'Copilot', 'Tide Table', 'Walk or wait, in one word', [
        'I want to open the page and see one word: walk or wait.',
        'The word is on top now, large, and below it the time until it changes. The table went to a second page.',
        'Exactly like that. The page has to work without a network too, there is none at the harbour.',
        'It keeps the times of the next 14 days and says how old they are.']),
    (24, 14, 'Codex', 'Paper Lanterns', 'Save after every move', [
        'My sister lost level 6 because her tablet went to sleep. Save after every move.',
        'It saves after every move now, 2 KB each, and opens exactly where she was, with the lanterns in motion.',
        'Great.', 'I tested it with the app closed in the middle of a gust.']),
    (29, 11, 'Claude', 'Moth Atlas', 'Which names do we show?', [
        'Latin names or English ones? People argue about it.',
        'Both, but not equally large. The common name helps people, the Latin one settles arguments.',
        'Common name large, Latin name small below it. In every language we add.',
        'It is a rule of the page template now, so new languages follow it.']),
    (34, 18, 'Claude', 'Attic Studio', 'Can the floor carry a desk and books?', [
        'The attic floor is from 1931. Can it carry a desk and 300 books?',
        'A desk, yes. Books are 180 kg on one spot. Along the wall that is fine, in the middle I would ask an engineer first.',
        'Then the books go along the wall.', 'I put it into the plan of the room: shelves only on the two long walls.']),
    (41, 10, 'Codex', 'Tide Table', 'First version of the tide page', [
        'I walk along the harbour path every morning and it is under water half of the time. Make a page that tells me when it is dry.',
        'The harbour office publishes the heights. The path is dry below 2.1 m, so the page compares the two. First version is ready.',
        'It works! I had dry feet today.', 'Good to hear. The limit of 2.1 m stands in one place if you want to be careful.']),
]

# Whose words a record rests on: a part of what was said above. (project, kind, title, that part, status)
RECORDS = [
    ('Genel', 'Tercih', 'Short answers first, details only when asked', 'Write to them like to a neighbour, no exclamation marks.', 'Geçerli'),
    ('Genel', 'Kural', 'Never send anything in my name: give me the text, I send it myself', 'Send me the text only, I send it myself.', 'Geçerli'),
    ('Moth Atlas', 'Karar', 'June decides about every correction of a name', 'June decides, always.', 'Geçerli'),
    ('Moth Atlas', 'Kural', 'The exact place of a sighting is never shown', 'We never show the exact place of a sighting, people send photos from their homes.', 'Geçerli'),
    ('Moth Atlas', 'Karar', 'Common name large, Latin name small below it', 'Common name large, Latin name small below it. In every language we add.', 'Geçerli'),
    ('Moth Atlas', 'Kural', 'Original photos are kept', 'keep the originals. June needs them to tell similar species apart.', 'Geçerli'),
    ('Moth Atlas', 'Karar', 'Volunteers need no account', 'They must not need an account for it, most of them come only once.', 'Geçerli'),
    ('Moth Atlas', 'Karar', 'At most ten suggestions a day from one address', 'Ten a day is enough as a limit.', 'Geçerli'),
    ('Paper Lanterns', 'Karar', 'No timer and no score', 'This game has no timer and no score, that is decided.', 'Geçerli'),
    ('Paper Lanterns', 'Kural', 'Every level teaches exactly one new thing', 'Every level teaches exactly one new thing, never two.', 'Geçerli'),
    ('Paper Lanterns', 'Kural', 'Mina decides about colours', 'Mina decides about colours, not the code.', 'Geçerli'),
    ('Paper Lanterns', 'Karar', 'The game saves after every move', 'Save after every move.', 'Geçerli'),
    ('Paper Lanterns', 'Tercih', 'Wind is heard and seen before it is felt', 'I want to hear it half a second before it moves the lanterns.', 'Geçerli'),
    ('Sourdough Club', 'Kural', 'No letter is longer than one screen on a phone', 'No letter may be longer than one screen on a phone, that is why people read them.', 'Geçerli'),
    ('Sourdough Club', 'Karar', 'The letter goes out on Friday at 6 pm, every second week', 'Then always Friday at 6 pm, every second week.', 'Geçerli'),
    ('Sourdough Club', 'Tercih', 'My last sentence stays as I wrote it', 'Leave my last sentence exactly as it is.', 'Geçerli'),
    ('Sourdough Club', 'Karar', 'The letter goes out every week', 'From now on the letter goes out every week.', 'Geçerli'),
    ('Attic Studio', 'Karar', 'The budget is 4,200 and does not grow', 'Write down that the budget is 4,200 and that it does not grow.', 'Geçerli'),
    ('Attic Studio', 'Karar', 'The window comes before the insulation', 'Okay, window first.', 'Geçerli'),
    ('Attic Studio', 'Tercih', 'Birch, and no visible screws', 'Use birch. And no visible screws, please.', 'Geçerli'),
    ('Attic Studio', 'Karar', 'Books stand along the walls only', 'Then the books go along the wall.', 'Geçerli'),
    ('Tide Table', 'Kural', 'The page works without a network', 'The page has to work without a network too, there is none at the harbour.', 'Geçerli'),
    ('Tide Table', 'Tercih', 'One word on top: walk or wait', 'I want to open the page and see one word: walk or wait.', 'Geçerli'),
    ('Paper Lanterns', 'Kural', 'Reeds bend in every level with wind', 'Do that in every level with wind.', 'İncelemede'),
    ('Moth Atlas', 'Tercih', 'A person sees at once that a suggestion arrived', 'show the person right away that their suggestion arrived.', 'İncelemede'),
]

# What is known from before, without a conversation in the example: it fills the memory and the atlas. (project, kind, agent, title)
MORE = [
    ('Genel', 'Kural', 'Claude', 'Ask before anything is deleted'),
    ('Genel', 'Tercih', 'Codex', 'Large, readable letters, also on a phone'),
    ('Genel', 'Kural', 'Claude', 'Say what was tested and what was not'),
    ('Genel', 'Tercih', 'Cursor', 'No pop-ups and no exclamation marks'),
    ('Genel', 'Kural', 'Codex', 'Look at the page on a phone before it is called done'),
    ('Moth Atlas', 'Kural', 'Claude', 'June sees every new photo before it is public'),
    ('Moth Atlas', 'Karar', 'Codex', 'The map shows the month, not the day'),
    ('Moth Atlas', 'Karar', 'Codex', 'Photos are made smaller before they travel'),
    ('Moth Atlas', 'Tercih', 'Claude', 'A quiet page: dark ground, large photo, few words'),
    ('Moth Atlas', 'Karar', 'Cursor', 'The list loads forty moths at a time'),
    ('Moth Atlas', 'Kural', 'Codex', 'No tracking and no cookies'),
    ('Moth Atlas', 'Bilgi', 'Claude', 'Most visits come after ten in the evening'),
    ('Moth Atlas', 'Karar', 'Codex', 'A moth without a name is called unknown, never guessed'),
    ('Moth Atlas', 'Kural', 'Claude', 'Every photo names the volunteer who took it'),
    ('Moth Atlas', 'Karar', 'Cursor', 'The search also understands misspelled names'),
    ('Paper Lanterns', 'Karar', 'Claude', 'The river is the only way to lose a lantern'),
    ('Paper Lanterns', 'Kural', 'Claude', 'No text in the levels, the picture explains'),
    ('Paper Lanterns', 'Karar', 'Codex', 'Runs on a tablet from 2019 without a stutter'),
    ('Paper Lanterns', 'Tercih', 'Claude', 'Music only at the end of a level'),
    ('Paper Lanterns', 'Karar', 'Codex', 'Undo goes back as far as you like'),
    ('Paper Lanterns', 'Kural', 'Codex', 'No purchases and no advertising in the game'),
    ('Paper Lanterns', 'Bilgi', 'Claude', 'Children find the second lantern before adults do'),
    ('Paper Lanterns', 'Karar', 'Cursor', 'Twelve levels, and not one more'),
    ('Paper Lanterns', 'Tercih', 'Claude', 'The night is dark blue, never black'),
    ('Paper Lanterns', 'Kural', 'Codex', 'A level is tested by somebody who never saw it'),
    ('Paper Lanterns', 'Karar', 'Claude', 'The game can be played without sound'),
    ('Sourdough Club', 'Kural', 'Claude', 'One recipe per letter, tested twice'),
    ('Sourdough Club', 'Karar', 'Codex', 'Leaving the list takes one click'),
    ('Sourdough Club', 'Kural', 'Codex', 'Addresses of readers are never passed on'),
    ('Sourdough Club', 'Tercih', 'Claude', 'Grams, not cups'),
    ('Sourdough Club', 'Karar', 'Claude', "Readers' questions are answered in the next letter"),
    ('Sourdough Club', 'Bilgi', 'Codex', 'Most readers open the letter on their phone'),
    ('Sourdough Club', 'Tercih', 'Claude', 'One photo on top, taken in daylight'),
    ('Sourdough Club', 'Karar', 'Cursor', 'The letters also stand on a page without a login'),
    ('Sourdough Club', 'Kural', 'Claude', 'No advertising in the letter'),
    ('Attic Studio', 'Kural', 'Claude', 'Nothing heavier than sixty kilos per square metre'),
    ('Attic Studio', 'Karar', 'Codex', 'White walls, one dark green one'),
    ('Attic Studio', 'Kural', 'Claude', 'Power sockets only where the electrician agreed'),
    ('Attic Studio', 'Tercih', 'Claude', 'Light from the side, not from above'),
    ('Attic Studio', 'Karar', 'Codex', 'The desk stands under the window'),
    ('Attic Studio', 'Bilgi', 'Claude', 'The slope leaves 1.10 metres on the left'),
    ('Attic Studio', 'Karar', 'Claude', 'The old floor stays and is sanded'),
    ('Attic Studio', 'Kural', 'Codex', 'Every receipt goes into the budget on the same day'),
    ('Tide Table', 'Karar', 'Codex', 'High water is marked, low water is not'),
    ('Tide Table', 'Kural', 'Codex', 'The time always stands in local time'),
    ('Tide Table', 'Karar', 'Claude', 'When in doubt the page says wait'),
    ('Tide Table', 'Tercih', 'Claude', 'Letters large enough for wet hands and bright sun'),
    ('Tide Table', 'Bilgi', 'Codex', 'The data of the harbour come once a year'),
    ('Tide Table', 'Karar', 'Cursor', 'No login, no cookies, nothing to install'),
]

STEWARD = [(1, 'inbox', 'approve', 'Original photos are kept', 'You said it clearly and gave the reason.'),
           (2, 'projects', 'fill_project', 'Paper Lanterns', 'The next step follows from the newest conversations.'),
           (5, 'projects', 'fill_project', 'Tide Table', 'You said that it waits for the new data.')]

# (days ago, scene, title, caption)
DRAWINGS = [
    (1, 'attic', 'A Shelf Under the Slope', 'The attic gets its first straight line, and it is made of birch.'),
    (2, 'river', 'The Lantern That Waits', 'Level nine learned to hold something back.'),
    (3, 'attic', 'Window First', 'Before anything else, the attic wanted a sky.'),
    (4, 'moth', 'Twelve Months of Wings', 'A map that knows the month and keeps the gardens secret.'),
    (5, 'sea', 'One Hour Too Early', 'The sea was on time. The clock was not.'),
    (6, 'bread', 'Eleven Hard Crusts', 'One answer for eleven kitchens, written like to a neighbour.'),
    (7, 'river', 'The River Without a Clock', 'The timer left, and the water went on.'),
    (8, 'moth', 'The Thousandth Photo', 'A thousand small visitors, and June has met them all.'),
    (10, 'moth', 'Forty at the Porch Light', 'A warm wind brought more wings than the page could carry.'),
    (12, 'river', "Mina's Blue", 'A darker river, and the lanterns glow as before.'),
    (14, 'attic', 'Quiet Glass', 'Three windows were weighed by the sound of rain.'),
    (17, 'bread', 'Friday, Six O’Clock', 'The letter found its hour, right before the baking.'),
    (20, 'sea', 'Walk or Wait', 'A whole harbour in one word.'),
    (24, 'river', 'A Sleeping Tablet', 'The lanterns stayed exactly where they were left.'),
    (29, 'moth', 'Two Names for One Moth', 'The large name is for people, the small one ends the argument.'),
    (34, 'attic', 'Three Hundred Books', 'An old floor was asked politely, and said: along the wall.'),
    (41, 'sea', 'Dry Feet', 'The first morning on which the path kept its promise.'),
]

# (project, the earlier decision, the later one, why both cannot hold)
AGAINST = [('Sourdough Club', 'The letter goes out on Friday at 6 pm, every second week', 'The letter goes out every week', 'The earlier record says every second week, the later one every week.')]

# (project, work, what the person said, days ago)
PUT_OFF = [('Sourdough Club', 'Make a list of topics for eight Fridays', 'We do the list later, the rye comes first.', 2)]

# (days ago, hour, agent, record, message, left a trace, said not to fit)
TOLD = [
    (0, 9, 'Claude', 'At most ten suggestions a day from one address', 'Did we set a limit for suggestions?', 1, 0),
    (0, 12, 'Codex', 'Wind is heard and seen before it is felt', 'How should the wind arrive in level 11?', 1, 0),
    (0, 15, 'Claude', 'My last sentence stays as I wrote it', 'Make the rye letter a bit shorter', 1, 0),
    (1, 10, 'Codex', 'Original photos are kept', 'Could we delete the large photos to save room?', 1, 0),
    (1, 16, 'Cursor', 'Birch, and no visible screws', 'How do I fix the sides of the shelf?', 1, 0),
    (2, 11, 'Claude', 'No timer and no score', 'What do we show at the end of level 9?', 1, 0),
    (2, 11, 'Claude', 'Every level teaches exactly one new thing', 'What do we show at the end of level 9?', 1, 0),
    (3, 14, 'Claude', 'Books stand along the walls only', 'What can I put under the window?', 0, 1),
    (4, 9, 'Codex', 'The exact place of a sighting is never shown', 'How exact should the points on the map be?', 1, 0),
    (5, 17, 'Claude', 'The page works without a network', 'Where do the times come from?', 0, 0),
]

WEEK = 'Several things went on side by side, and each of them got a little further.'
# What was done in the conversations of that many days ago, in one sentence, for the page of the week.
DONE = {1: {'Moth Atlas': 'Photos have small copies now; the list opens in 1.1 seconds on an old phone instead of 9.', 'Attic Studio': 'The shelf under the slope has its cutting list, in birch and without visible screws.'},
        2: {'Paper Lanterns': 'Level 9 found its new idea: making a lantern wait.', 'Sourdough Club': 'Readers asked for more letters, and the list of topics was put off.'},
        3: {'Attic Studio': 'The window moved ahead of the insulation, and the budget was written down.'}, 4: {'Moth Atlas': 'The map of sightings by month is done, with rounded places.'},
        5: {'Tide Table': 'The wrong times are fixed; the project waits for the harbour office.'}, 6: {'Sourdough Club': 'Eleven readers with a hard crust got one answer.'},
        7: {'Paper Lanterns': 'The timer and the stars for speed left the game.'}, 8: {'Moth Atlas': 'The volunteers got a letter for the thousandth photo.'},
        10: {'Moth Atlas': 'The list that slowed down in a night of forty photos is fast again.'}, 12: {'Paper Lanterns': "Mina's new river is in the game, as bright as before."},
        14: {'Attic Studio': 'Three offers for the window were compared, and the quiet one won.'}}
