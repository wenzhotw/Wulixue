MAN={'nose/nose-scale-horiz-decr':0,'nose/nose-scale-depth-decr':0,'nose/nose-scale-vert-decr':0,'nose/nose-volume-decr':0,'nose/nose-volume-incr':.35,'chin/chin-width-decr':0,'chin/chin-bones-decr':0,'chin/chin-height-decr':0,'head/head-round':0,'head/head-oval':0,'mouth/mouth-scale-horiz-decr':.15,'eyes/eye-height2-incr':.5,'eyes/eye-height1-incr':.1,'eyes/eye-height3-incr':.1}
OLD={**MAN,'head/head-age-decr':0,'head/head-age-incr':.8,'cheek/cheek-bones-decr':0,'cheek/cheek-volume-incr':0,'cheek/cheek-bones-incr':.5,'eyes/eye-bag-decr':0}
CAST=dict(
 hero=dict(bag=True,fringe=True,budget=.85),
 ferryman=dict(top='#6b7f86',pants='#8d8a78',trim='#c9c2ae',sash='#5a5348',beard='#e2ded5',hair='#cfcbc2',skin='#cf9a70',lip='#b5735c',shoes='#a98a5d',male=1.,old=.75,eyek=1.18,headk=1.36,iris='#4a3426'),
 elder=dict(top='#4b4a5e',pants='#5d5a55',trim='#cbb26a',sash='#8a6a3a',hat='cap',beard='#eeeae2',hair='#dcd8d0',male=1.,old=.9,eyek=1.15,headk=1.36,robe=True,iris='#4a3426',skin='#e8b48e'),
 teawoman=dict(top='#5c8a5a',pants='#36465c',trim='#f0e4c4',sash='#c9563a',hat='scarf',queue=False,skirt=True,male=0.,iris='#5a3a22',lip='#d07a6e'),
 merchant=dict(top='#a8583a',pants='#4a4238',trim='#e6c36a',sash='#3a3a4e',hat='cap',male=1.,old=.2,weight=1.,eyek=1.25,headk=1.38,iris='#4a3020'),
 keeper=dict(top='#3f5d8c',pants='#e6e0d0',trim='#e9e2cc',sash='#c9a24a',hat='tao',beard='#4a4440',robe=True,queue=False,male=1.,old=.4,eyek=1.2,headk=1.38,iris='#3f2c20'),
 farmer=dict(fringe=True,top='#b7a27a',pants='#6d6653',trim='#8a7450',sash='#5e4a34',skin='#cf9a70',lip='#b5735c',shoes='#8a6a48',male=1.,old=.15,eyek=1.28,headk=1.4,iris='#4a3020'),
 dyer=dict(top='#2f5487',pants='#22395c',trim='#a9c4de',sash='#dfe8ef',hat=None,queue=False,bun=True,male=0.,old=.1,skirt=True,iris='#4d3323',lip='#cf776c'),
 guide=dict(fringe=True,top='#7a3f38',pants='#3f3b38',trim='#e2d6bb',sash='#d9a441',hat=None,queue=True,skin='#c48f66',lip='#b06a55',hair='#1e1a1a',shoes='#6a4a34',male=.1,iris='#3d2618'),
)
for k,v in CAST.items():
    if k!='hero': v.setdefault('bag',False); v.setdefault('budget',.5)
for k,f in dict(ferryman={**OLD,'nose/nose-hump-incr':.5},elder={**OLD,'head/head-oval':.5},merchant={**MAN,'head/head-round':1.,'cheek/cheek-volume-incr':1.,'neck/neck-double-incr':.6,'nose/nose-flaring-incr':.6},keeper={**MAN,'head/head-rectangular':.5},farmer={**MAN,'head/head-square':.6,'nose/nose-flaring-incr':.4}).items(): CAST[k]['face']=f
