import re
# classes drawn: 0..10 keep the page's old order
NAMES=['broadleaf','washingtonia','date palm','olive','cypress','eucalyptus','ficus','jacaranda','tamarisk/acacia','stone pine','poinciana','sycamore fig','aleppo pine','tipuana','bauhinia','chinaberry','ceiba','plumeria','carob/schinus','brachychiton','sissoo','hackberry/oak (bare)','sacred fig','citrus','shrub tree','bougainvillea','low palm','araucaria']
R=[ # order matters
(18,r'פי?לפי?ל\w*ון|פלפלון|schinus|ל[יג]*[או]?ו?נ?ו?ו?נ?ריו?[הת] פי?טרסון|lagunar|סיזי?גי|תוו?יה מז'),
(21,r'לגו?סטר|לגרסטר|lagerstr|רימון|punica|palmat|כפני|בומבקס? אליפ'),
(15,r'ספיון|sapi'),(0,r'מילה|קיגל|kigel|קתרוס|דיפסיס(?!.)|fraxin|cordia'),(26,r'רובו?ל|דיפסיס|בננה|סטרלצ'),
(12,r'כוזהר|טו?ו?[כק]ס[וי]?ד'),(16,r'בומבק'),
(4,r'ברוש(?! ביצות)|ברווש|cupress|thuja|juniper|ערער|טוי'),
(27,r'אראוק|araucar'),
(16,r'כור[יז]+[הי]|קורי[סז]|צ?ייבה|סייבה|בקבוקית|choris|ceiba|אדנסוני|באובב'),
(1,r'ו?ושינגט|washington|ליוויסט|לווינסט|לויסט|לוינסט|livist'),
(26,r'צי?י?קס|cycas|סבל|sabal|שמרופס|chamaer|ברה?ייה|ברוטייה|בוטי[הא]|brahea|butia|טרכיקר|trachyc|דקל ננס|דקל מניפ|רב?ליני|יוקה|yucca|דרקונ|דרצנ|dracaen|סטרליצ|strelit|תמר רובליני|רובל|רוביליני|roebel|פנדנ|נולינ|beaucarn'),
(2,r'תמר|phoenix|סיאגר|syagr|דקל|palm|ארכונט|רויסטונ|royst|קוקו|קוקס'),
(3,r'זית|olea|פילירי|phillyr'),
(12,r'אורן (ירוש|קנרי|קפר|ברוט|ארוך)|pinus (hal|can|bru)|קוז?הרינ|קזוארינ|קזו|casuar|ארז|cedrus|מטה?סק|טקסוד|taxod'),
(9,r'אורן|pinus'),
(5,r'איי?קל[יו]|אקל[יו]|eucal|corymb|קורימבי|מללו|melaleu|גרוויל|grevil'),
(11,r'שקמה|שיקמה|sycomor'),
(22,r'קדוש|religio'),
(6,r'פיק|ficus|התאנה'),
(7,r'סיגלון|סגלון|jacar|פנסית|markham|ספתוד|spathod'),
(10,r'צאלון|צאילון|delonix|פל?א?לתפו|פלטופור|פלתפו|peltoph|אלמוגן|erythri|אלביצ|albiz|אנט?רולוב|enterol|שיטת הגג|סמנאה|ינבוט|prosop|פרקינס|parkins'),
(13,r'מכנף|מכני?ף|tipuan'),
(14,r'בוהי?נ|bauhin'),
(20,r'סיסם|סי[סש][םמ]|dalberg|מי?גלון|megal|פונגמ|pongam|מילטי|millet|רובינ|robin|אילנט|ailan|סופור|sophor|ספורה|סיפורה|styph|גלדיצ|gledit'),
(8,r'אשל|tamari|שיט[הת]|acacia|vachell|senegal'),
(15,r'איזדרכת|אזדרכת|melia|ק[לו]+ריוט|קולרוט|קלרי?וטר|koelreu|קלוריו'),
(17,r'פלומ[ריא]|plumer|פיטנה|אלמוג'),
(19,r'ברכ|brachy|קיגל|kigel|פירמי|דומבי|סטרקול|sterculi|אגתיס'),
(23,r'הדר(?!וף)|citrus|חושחש|לימון|תפוז|אשכולית|קלמנ|מנדרינ|פומל|קומקו'),
(25,r'בוגנוי|בוגונ|bougain'),
(24,r'הב?יב?יסקוס|שיי?ח|ית?רופי?[הת]|חלבלוב|קל?ליאנד|גוי?א|פיג|מתחלית|דק פרי|קלי+סטימ|קילסט|הרדוף|nerium|היב[יס]+ק|hibisc|לגו?סטר|לגרסטר|lagerstr|רימון|punica|גדר|פיטוספ|pittosp|ויבורנ|viburn|לנטנ|ליגוסט|ligustr|הדס|myrt|דודונ|dodon|קליסט|calliste|מורינג|טקומ|tecoma|תבטי|thevet|קסי[יה]|cassia|סנ[אה]|senna|מטרוסיד|metros|פוטיני|photin|ער אציל|laurus|אבוקד|גויאב|שסק|eriobot|פיג[ו]'),
(18,r'קרבל|שי?פלי?רה|מקדמי|קינמון|חרוב|cerato|פל?י?פל?[ילו]+ן|schinus|אלון (הגלע|מצוי|ה?שעם|ורוד)|quercus (cal|ilex|sub)|קופני|קופיני|קופונ|cupan|אנקרד|מילה|cordia|kord|מגנול|magnol|ספיון|sapi|סינדינ|syzyg|מנגו|mangif|ליצ|חובז|שלטית|peltop|מיל[הא]'),
(21,r'מי+ש|celtis|אלון|querc|אולמ|ulmus|בוקי?צי?[הי]|זלקו|zelk|תות|morus|אדר |acer|אלה |אלת|pistaci|צפצפ|popul|ערבה|salix|מילי|מייס|פקאן|carya|אגוז|juglan|דולב|platan|שקד|prunus|אפרסק|שזיף|אגס|תפוח|שיזף|ziziph|כרבל|טבבוי|טאבב|tabeb|handroan|כליל|cercis|פרוטל|מילא|פרסימ|אפרסמ|ליקויד|liquid|פראקס|fraxi|חורי'),
]
R=[(k,re.compile(p,re.I)) for k,p in R]
def cls(he,la):
    s=((he or '')+' | '+(la or '')).strip()
    for k,p in R:
        if p.search(s): return k
    return 0
if __name__=='__main__':
    import json,collections as C
    F=json.load(open('628.json')); un=C.Counter(); by=C.defaultdict(C.Counter); n=C.Counter()
    for f in F:
        a=f['attributes']; k=cls(a['tree_name'],a['scientific_name']); nm=(a['tree_name'] or '')+'|'+(a['scientific_name'] or ''); n[k]+=1; by[k][nm]+=1
    for k in range(28): print(k,NAMES[k],n[k],'; '.join(f'{a}:{c}' for a,c in by[k].most_common(200 if k==0 else 45)))
