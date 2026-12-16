MATRICES={"Protanopia":((.567,.433,0),(.558,.442,0),(0,.242,.758)),"Deuteranopia":((.625,.375,0),(.7,.3,0),(0,.3,.7)),"Tritanopia":((.95,.05,0),(0,.433,.567),(0,.475,.525))}
def simular(rgb,perfil):
    return tuple(max(0,min(255,round(sum(a*b for a,b in zip(row,rgb))))) for row in MATRICES[perfil])
