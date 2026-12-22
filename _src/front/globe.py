# The whole building as a small model, from the site's own floor plan (_src/building-3d/geometry.js), for the snow globe.
import sys, os, re; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from toys import *
src=open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'../building-3d/geometry.js')).read(); K=1/98; CX,CY=313.5,497
MASS=[(int(a),b,[float(x) for x in c.split(',')],'plaster' in d) for a,b,c,d in re.findall(r"\{ wing: (\d), type: '(\w+)', r: \[([\d., ]+)\]([^}]*)\}",src)]
X=lambda u:(u-CX)*K; Y=lambda v:-(v-CY)*K; HB,HP,HA=.50,.66,.16  # taller than life, like a toy
def scene(night):
    red,cream=mat('#b04c32',.8,bump=.35,bscale=22),mat('#efe1c6',.8); win={1:(bmesh.new(),mat('#ffd287',.4,emit=5 if night else 1.5)),0:(bmesh.new(),mat('#3a4f66' if night else '#6f8aa3',.25,coat=.4))}; rnd=random.Random(7); fr=bmesh.new(); rects=[r for _,_,r,_ in MASS]
    for wing,typ,(u0,u1,v0,v1),pl in MASS:
        h={'body':HB,'pavilion':HP,'link':HB-.03}[typ]; x0,x1,y0,y1=X(u0),X(u1),Y(v1),Y(v0); w,d=x1-x0,y1-y0; c=((x0+x1)/2,(y0+y1)/2)
        box((w,d,h),(*c,h/2+.04),cream if pl else red,.004); 
        if typ=='body': box((w-.0,d-.1,HA),(*c,h+HA/2+.04),mat('#d9cdb9',.8),.006); snow(w+.0,d-.06,.06,(*c,h+HA+.035),seed=u0,res=.06); snow(w,d+.02,.035,(*c,h+.032),seed=v0,res=.06)
        else: box((w+.02,d+.02,.03),(*c,h+.045),mat('#d9cdb9',.8),.006); snow(w+.01,d+.01,.07,(*c,h+.055),seed=u0,res=.05)
        rows=4 if typ!='pavilion' else 5
        for side,(L,fx) in enumerate(((w,lambda t:(x0+t,y0-.002,0)),(w,lambda t:(x0+t,y1+.002,0)),(d,lambda t:(x0-.002,y0+t,1)),(d,lambda t:(x1+.002,y0+t,1)))):
            n=max(1,int(L/.098))
            for k in range(n):
                px,py,s=fx((k+.5)*L/n); uu,vv=px/K+CX,CY-py/K
                if any(r[0]+.5<uu<r[1]-.5 and r[2]+.5<vv<r[3]-.5 for r in rects): continue
                if any(r is not None and abs(uu-r[0])<1.2 and r[2]<vv<r[3] and side==3 or abs(uu-r[1])<1.2 and r[2]<vv<r[3] and side==2 or abs(vv-r[2])<1.2 and r[0]<uu<r[1] and side==0 or abs(vv-r[3])<1.2 and r[0]<uu<r[1] and side==1 for r in rects if r!=[u0,u1,v0,v1]): continue
                for f in range(rows):
                    z=.04+h*(f+.5)/rows; bm=win[1 if rnd.random()<.62 else 0][0]; g=bmesh.ops.create_cube(bm,size=1)['verts']; bmesh.ops.scale(bm,vec=(.012,.038,.066) if s else (.038,.012,.066),verts=g); bmesh.ops.translate(bm,vec=(px,py,z),verts=g)
        zz=h+.04; tubepts=[(x0-.012,y0-.012,zz),(x1+.012,y0-.012,zz),(x1+.012,y1+.012,zz),(x0-.012,y1+.012,zz)]
        for a,b in zip(tubepts,tubepts[1:]+tubepts[:1]): tube([a,b],.0065,mat('#ffcf7d',.4,emit=16 if night else 5),res=2)
    for bm,m in win.values(): obj(bm,m,smooth=None)
    lathe([(2.62,-.05),(2.62,.0),(.01,.0)],(0,0,0),SNOW(),seg=96)
    bm=bmesh.new(); seg=96; R=2.6; rows=[]
    for t in range(1,27): rr=R*t/26; rows.append([bm.verts.new((rr*math.cos(2*math.pi*k/seg),rr*math.sin(2*math.pi*k/seg),(.035+.03*noise.noise(Vector((rr*2*math.cos(2*math.pi*k/seg),rr*2*math.sin(2*math.pi*k/seg),2))))*(1 if t<26 else 0))) for k in range(seg)])
    for a,b in zip(rows,rows[1:]):
        for k in range(seg): bm.faces.new((a[k],a[(k+1)%seg],b[(k+1)%seg],b[k]))
    c0=bm.verts.new((0,0,.035)); [bm.faces.new((c0,rows[0][k],rows[0][(k+1)%seg])) for k in range(seg)]; obj(bm,SNOW(),smooth=180)
    # the courtyard: the big tree, the ice rink with skaters, a carousel
    tree((X(395),Y(445),.03),1.3,lights=['#ffcf7d','#ffcf7d','#ff9a6b'],star=True,seed=2); lathe([(.36,0),(.37,.02),(.35,.03),(.01,.03)],(X(405),Y(548),.03),mat('#bfe0f5',.12,coat=1),seg=48)
    for k,(a,c,hh) in enumerate(((.4,'#C8463D','#E2BE34'),(2.1,'#2E9A84','#C8463D'),(3.6,'#E2BE34','#26457D'),(5.2,'#D2378F','#2E9A84'))): neighbour((X(405)+.21*math.cos(a),Y(548)+.21*math.sin(a),.06),.21,c,k,hat=hh,arms=((70,10),(70,-10)),rot=a*57)
    g=group((X(235),Y(545),.05)); cyl(.22,.03,(0,0,0),mat('#C8463D',.5),parent=g); cyl(.02,.3,(0,0,0),mat('#e9b93a',.3,metal=1),parent=g)
    for k in range(12):
        a0,a1=2*math.pi*k/12,2*math.pi*(k+1)/12; bm=bmesh.new(); v=[bm.verts.new(p) for p in((.25*math.cos(a0),.25*math.sin(a0),.27),(.25*math.cos(a1),.25*math.sin(a1),.27),(0,0,.42),(.25*math.cos(a0),.25*math.sin(a0),.23),(.25*math.cos(a1),.25*math.sin(a1),.23))]; bm.faces.new((v[0],v[1],v[2])); bm.faces.new((v[3],v[4],v[1],v[0])); obj(bm,mat('#fbf3e4' if k%2 else '#C8463D',.5),parent=g,smooth=None)
    [ (cyl(.006,.24,(.17*math.cos(a),.17*math.sin(a),.02),mat('#e9b93a',.3,metal=1),parent=g),ball(.035,(.17*math.cos(a),.17*math.sin(a),.12),mat(c,.4),scale=(1.5,.8,1),parent=g,rot=(0,0,a+1.57),seg=14)) for a,c in ((k*1.047,['#4F82C0','#E2BE34','#2E9A84'][k%3]) for k in range(6))]
    for k,(u,v,h) in enumerate(((215,430,.42),(250,405,.34),(225,590,.36),(330,590,.4),(430,600,.34),(360,410,.36),(425,500,.32))): tree((X(u),Y(v),.03),h,seed=k,lights=['#ffcf7d'] if k%2 else False)
    rnd=random.Random(3); k=0
    while k<17:  # trees and neighbours around the house
        a=rnd.uniform(0,6.283); r=rnd.uniform(2.05,2.42); x,y=r*math.cos(a),r*math.sin(a); u,v=x/K+CX,CY-y/K
        if 108<u<520 and 312<v<680: 
            r=2.42; x,y=r*math.cos(a),r*math.sin(a); u,v=x/K+CX,CY-y/K
            if 112<u<516 and 316<v<676: continue
        tree((x,y,.02),rnd.uniform(.32,.55),seed=k,lights=['#ffcf7d','#ff8d6b','#8fb8ff'] if k%3==0 else False); k+=1
    for a,c,hh in((-1.72,'#C8463D','#f6efe2'),(-1.5,'#4F82C0','#E2BE34'),(.4,'#E8892B','#2E9A84'),(2.0,'#8E4FA0','#C8463D'),(3.5,'#2E9A84','#E2BE34')): neighbour((2.0*math.cos(a),2.0*math.sin(a),.03),.27,c,abs(int(a*3))%6,hat=hh,arms=((140,10),(25,20)),rot=a*57.3+90)
    snowman((2.02*math.cos(-1.25),2.02*math.sin(-1.25),.03),.3,-10)
def sun_way(night): from mathutils import Euler; return Euler((.7,-.5,0) if night else (.78,-.55,0))
def light(night):
    if night: world('#2b4279',.62); lamp('SUN',(0,0,9),1.2,'#a9c2ff',.2,rot=sun_way(night))
    else: world('#e3ecf9',.9); lamp('SUN',(0,0,9),3.0,'#fff0db',.1,rot=sun_way(night))
if __name__=='__main__':
    what,night,px,spp,thr=sys.argv[1],sys.argv[2]=='night',int(sys.argv[3]),int(sys.argv[4]),int(sys.argv[5]); m='night' if night else 'day'
    reset(); cam=lambda: camera((0,-13.5,7.4),(0,0,1.3),84)
    if what=='house':  # the still picture, for browsers that cannot draw the model of globe_model.py
        scene(night); piv=bpy.data.objects.new('p',None); C.scene.collection.objects.link(piv)
        for o in list(C.scene.collection.objects):
            if o is not piv and o.parent is None: o.parent=piv
        light(night); cam()
        piv.rotation_euler=(0,0,.62); render(f'out/house-{m}.png',px,px,spp,True,exposure=.2 if night else 0,threads=thr)
    else:  # stand and glass on their own
        light(night); cam()
        if what=='stand':
            lathe([(2.5,-.86),(2.7,-.84),(2.76,-.74),(2.68,-.62),(2.62,-.5),(2.66,-.14),(2.74,-.04),(2.7,.0),(2.55,-.01)],(0,0,0),mat('#4d2a18',.42,coat=.35,bump=.12,bscale=9),seg=128); torus(2.71,.03,(0,0,-.03),mat('#d8a94a',.25,metal=1))
            # an enamel sign with the name on the front of the wooden foot, bent around it
            def bend(o,r):
                for v in o.data.vertices: a=v.co.x/r; d=v.co.y; v.co.x,v.co.y=(r-d)*math.sin(a),-(r-d)*math.cos(a)
            def word(text,size,z,m,r):
                cu=bpy.data.curves.new('t','FONT'); cu.body=text; cu.font=bpy.data.fonts.load(os.path.abspath(sys.argv[6])); cu.size=size; cu.align_x='CENTER'; cu.align_y='CENTER'; cu.extrude=.006; cu.space_character=1.04
                t=bpy.data.objects.new('t',cu); C.scene.collection.objects.link(t); C.view_layer.update(); me=bpy.data.meshes.new_from_object(t.evaluated_get(C.evaluated_depsgraph_get())); bpy.data.objects.remove(t)
                for v in me.vertices: v.co=(v.co.x,-v.co.z,v.co.y)
                o=bpy.data.objects.new('word',me); C.scene.collection.objects.link(o); me.materials.clear(); me.materials.append(m); bend(o,r); o.location=(0,0,z)
            def plate(w,h,z,m,r,t=.03):
                bm=bmesh.new(); n=40; c=.06; quad=[]
                for k in range(n+1):
                    x=-w/2+w*k/n; e=min(x+w/2,w/2-x); hh=h/2-(c-math.sqrt(max(0,c*c-(c-e)**2)) if e<c else 0); quad.append([bm.verts.new((x,y,zz)) for y,zz in ((-t,-hh),(-t,hh),(t,hh),(t,-hh))])
                for a,b in zip(quad,quad[1:]):
                    for i in range(4): bm.faces.new((a[i],b[i],b[(i+1)%4],a[(i+1)%4]))
                bm.faces.new(quad[0]); bm.faces.new(quad[-1][::-1]); bmesh.ops.recalc_face_normals(bm,faces=bm.faces); o=obj(bm,m,smooth=30); bend(o,r); o.location=(0,0,z)
            plate(2.0,.42,-.33,mat('#2d5a4a',.25,coat=1),2.7); plate(1.92,.34,-.33,mat('#fffaf0',.25,coat=1),2.715); word('Spindlersfeld',.27,-.335,mat('#24190f',.3,coat=1),2.752)

        else: ball(2.86,(0,0,.98),mat('#ffffff',.0,trans=1,ior=1.45),seg=128); C.scene.cycles.film_transparent_glass=True
        C.scene.camera.data.sensor_fit='HORIZONTAL'; render(f'out/{what}-{m}.png',px,round(px*(1.12 if what=='stand' else 1)),spp,True,threads=thr)  # the foot reaches further down than the glass
