import ctypes as C, math, json, sys
from pathlib import Path
lib=C.CDLL(str(Path(sys.argv[1]).resolve()));P=C.c_void_p;I=C.c_int;F=C.c_float;S=C.c_char_p;V=C.POINTER(F)
def fn(n,ret,args):
 f=getattr(lib,n);f.restype=ret;f.argtypes=args;return f
err=fn('nm_last_error',I,[P,I])
def ok(v):
 if v<0:
  b=C.create_string_buffer(2048);err(b,2048);raise RuntimeError(b.value.decode())
 return v
ok(fn('nm_unlock_own',I,[S])(None))
own=fn('nm_own_character',I,[P,I]);buf=C.create_string_buffer(own(None,0));own(buf,len(buf));g=buf.value
ok(fn('nm_init_character',I,[S])(g)); build=fn('nm_build_from_character',P,[S])(g)
world=fn('nm_world_create',P,[])()
ok(fn('nm_world_add_floor',I,[P,F,F,F,F])(world,0,0,0,60))
a=fn('nm_agent_create',P,[P,V,F,F])(build,None,0,1)
ok(fn('nm_agent_task_balance',I,[P,P,S,V])(a,world,b'*',None))
step=fn('nm_world_step_agents',I,[P,C.POINTER(P),I,F,I]);agents=(P*1)(a)
read=fn('nm_agent_get_part_transforms',I,[P,V,I]);frames=(F*147)()
mask=fn('nm_agent_grip_mask',I,[P]);contact=fn('nm_agent_get_part_contact',I,[P,I])
msg=fn('nm_msg_send_text',I,[P,P,S])
boxes=fn('nm_world_set_boxes',I,[P,V,I])
def tick():
 ok(step(world,agents,1,1/60,1));ok(read(a,frames,21));assert all(math.isfinite(x) for x in frames)
def p(k):return tuple(frames[k*7:k*7+3])
def start(pos,instance):
 t=','.join(str(x) for x in pos)
 ok(msg(a,world,('grab start=true useLeft=true useRight=false dontLetGo=true justbrace=false linegrab=false surfaceGrab=false instanceIndex=%d pos2=%s normalL=-1,0,0 grabDist=2 reachAngle=3.14 oneSideReachAngle=0 grabStrength=0.85 grabHoldMaxTimer=5'%(instance,t)).encode()))
for _ in range(60):tick()
print('initial',p(16),p(14))
target=p(16);start(target,-1)
empty=[]
for _ in range(12):tick();empty.append(mask(a))
assert max(empty)==0, 'grip latched without geometry'
ok(msg(a,world,b'grab start=false'))
for _ in range(20):tick()
h=p(16);center=(h[0]+0.07,h[1],h[2])
box=(F*13)(*center,0,0,0,1,.045,.07,.07,0,0,0)
ok(boxes(world,box,1));start((-.045,0,0),0)
m=[];c=[]
for _ in range(90):
 tick();m.append(mask(a));c.append(contact(a,16))
assert max(m)==1 and sum(x!=0 for x in m)>=80, 'palm never held the real box contact'
assert all(v!=0 for v,g in zip(c,m) if g), 'grip disabled the collision contact'
print(json.dumps(dict(no_air_grip=max(empty)==0,box_grip_max=max(m),contact_flags=max(c),contact_frames=sum(x!=0 for x in c),grip_frames=sum(x!=0 for x in m))))
ok(boxes(world,None,0))
for _ in range(4):tick()
print('grip on removed object:',mask(a));assert mask(a)==0
