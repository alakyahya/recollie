"""How well a record fits a question by its words, and how sure that is.

A rare word says more than a common one, a word in the title more than one in the text, and two forms of a word count as one: "kiram" finds
"kira", "sözleşmesini" finds "sözleşme". The answer of an agent that asks is ranked with it; what reaches an agent unasked has to be `sure`.
The numbers below were fitted on 720 invented questions and looked at on 160 others, half of which no record answers.
"""
import bisect
import collections
import math

# Words that stand in every question and say nothing about its subject. In other languages their frequency has to do.
COMMON = frozenset('''ve ile bir bu su o da de ki mi mu ne nasil niye neden hangi kac kim icin ya yani ama fakat cok daha en var yok gibi diye kadar
sonra once sey seyi bana sana ben sen biz siz onu bunu sunu onun bunun benim senin bizim her hic ise hem veya olan olarak oldu olur olsun olacak
degil evet hayir tamam lutfen acaba galiba artik simdi hala bile sadece yine gene falan filan iste boyle oyle soyle nerede nereye neydi neyi neler
zaman hani kanka
the a an of to in on for and or is are was were be been do does did what which who how why when where it its this that these those i you we he she
they my your our me us with from at as by not no yes can could should would will have has had about there please so if then than just any some'''.split())
TITLE, EVEN, SOON = 2.0, .6, 1.2  # what a word in the title adds, how much long texts are held back, how soon repeating a word stops counting
SMALL = 400  # in a small memory a word is not common because two of its ten records have it
RARE = 2.0


def alike(asked, found):
    """How surely two words are forms of one word, from 0 to 1."""
    if asked == found:
        return 1
    short, long = sorted((len(asked), len(found)))
    same = next((at for at, (one, other) in enumerate(zip(asked, found)) if one != other), short)
    if any(map(str.isdigit, asked + found)):  # 2025 is no form of 2026
        return 0
    if same == short and same > 2:
        return .9 if same > 3 else .75 if long < 8 else 0
    if same > 3 and same >= short - 2 and long - same < 7:
        return .75 if same > 4 else .55
    return .5 if same > 5 else 0


class Index:
    """The words of the records: words[word][record] = (times in the text, in the title)."""
    def __init__(self, notes, terms):
        self.terms, self.size, self.words, self.long = terms, len(notes), collections.defaultdict(dict), {}
        for n in notes:
            body = terms(n.get('body') or '')
            self.long[n['id']] = len(body) + 1
            for word, times in collections.Counter(body).items():
                self.words[word][n['id']] = (times, 0)
            for word in {*terms(n['title']), *terms(n['project'])}:
                self.words[word][n['id']] = (self.words[word].get(n['id'], (0, 0))[0], 1)
        self.sorted, self.usual = sorted(self.words), sum(self.long.values()) / max(1, self.size)

    def forms(self, word):
        if len(word) < 3:
            return [(word, 1)] if word in self.words else []
        at, found = bisect.bisect_left(self.sorted, word[:3]), []
        while at < len(self.sorted) and self.sorted[at].startswith(word[:3]):
            if same := alike(word, self.sorted[at]):
                found.append((self.sorted[at], same))
            at += 1
        return found

    def look(self, words):
        """{record: Fit} for every record that has one of the words."""
        points, whole = collections.defaultdict(Fit), 0
        for word in words:
            if word in COMMON or len(word) < 2 and not word.isdigit():
                continue
            best = {}
            for form, same in self.forms(word):
                for id, (times, title) in self.words[form].items():
                    worth = same * (times * (SOON + 1) / (times + SOON * (1 - EVEN + EVEN * self.long[id] / self.usual)) + TITLE * title)
                    if worth > best.get(id, (0, 0))[0]:
                        best[id] = worth, same
            rare = math.log(1 + (max(self.size, SMALL) - len(best) + .5) / (len(best) + .5))
            whole += rare
            for id, (worth, same) in best.items():
                fit = points[id]
                fit.worth += rare * worth
                fit.part += rare * same
                fit.rare += rare > RARE
                fit.words.append(word)
        for fit in points.values():
            fit.part /= whole
        return dict(points)


class Fit:
    __slots__ = ('worth', 'part', 'rare', 'words')

    def __init__(self):
        self.worth, self.part, self.rare, self.words = 0, 0, 0, []  # points, the share of the question that is found, rare words, all words

    @property
    def points(self):
        return self.worth * (.3 + self.part)


NOTHING = Fit()
# What each of the `signs` counts, after the number to start from: by the words alone (4 signs), and with the meaning of the texts (5).
WEIGHTS = {4: (-8.329, 1.39, 2.038, .115, 2.237), 5: (-8.691, 2.034, 1.039, .219, 5.93, .218)}
BESIDE = .15  # how far behind the best one another record may be to come with it
LATER, SAME = .5, .6  # the same for a later record that is about nearly the same as the best one, and how near the two have to be
SURE = {4: .5, 5: .4}  # from here on a record may reach an agent that did not ask for it; words alone mislead more easily


def signs(first, second, near=(), first_near=0):
    """What speaks for the best record: how much of the question it has, its points and its rare words. Then by the words alone how far the
    second one is behind, and with the meaning how near it is and how far that stands out from all the others."""
    found = [first.part, math.log1p(first.worth), min(first.rare, 5)]
    if not near:
        return [*found, (first.points - second.points) / (first.points or 1)]
    usual = sum(near) / len(near)
    spread = math.sqrt(sum((value - usual) ** 2 for value in near) / len(near)) or 1
    return [*found, first_near, (first_near - usual) / spread if len(near) > 30 else 3]


def confidence(found):
    """How likely the best record answers the question, from 0 to 1, less what it takes to be sure: 0 and more is sure."""
    start, *weights = WEIGHTS[len(found)]
    return 1 / (1 + math.exp(-start - sum(weight * sign for weight, sign in zip(weights, found)))) - SURE[len(found)]
