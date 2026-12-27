/* DRUP checker: RUP-verify every added clause, honour deletions.
   Usage: drup_check formula.cnf proof.drup
   CNF: DIMACS (p cnf nvars nclauses, clauses 0-terminated).
   Proof: lines of literals 0-terminated; 'd ... 0' deletion.
   Exit 0 iff every addition is RUP wrt current DB and empty clause derived. */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>

static void *xrealloc(void *p, size_t n){ p=realloc(p,n); if(!p){fprintf(stderr,"OOM\n");exit(2);} return p; }

/* clause store */
static int *pool=NULL; static int *spool=NULL; static size_t pool_n=0, pool_cap=0;
static int *coff=NULL, *clen=NULL; static char *cdel=NULL; static int *hnext=NULL;
static size_t nc=0, nc_cap=0;
static int nvars=0;
static signed char *assign=NULL; static int base_conflict_flag=0; /* -1 false 0 unassigned 1 true, by var */
static int *trail=NULL; static size_t trail_n=0, trail_cap=0;
/* watchers per literal index: lit>0 -> 2*v, lit<0 -> 2*v+1 */
typedef struct { int *ids; size_t n, cap; } WList;
static WList *watch=NULL; static WList *occ=NULL; static int *seen=NULL; static int seen_gen=0;
static int lit_idx(int lit){ int v=abs(lit); return 2*v + (lit<0?1:0); }
static int lit_val(int lit){ signed char a=assign[abs(lit)]; if(!a) return 0; return (a>0)==(lit>0)?1:-1; }

static int cmp_int(const void*a,const void*b){ int x=*(const int*)a,y=*(const int*)b; return (x>y)-(x<y); }

static void watch_add(int lit,int cid){
  WList*w=&watch[lit_idx(lit)];
  if(w->n==w->cap){ w->cap=w->cap?w->cap*2:16; w->ids=xrealloc(w->ids,w->cap*sizeof(int)); }
  w->ids[w->n++]=cid;
}
/* hash map sorted-clause -> ids (chaining via hnext) */
static int *htable=NULL; static size_t hsize=0;
static uint64_t clause_hash(const int*lits,int n){
  uint64_t h=1469598103934665603ULL ^ (uint64_t)n;
  for(int i=0;i<n;i++){ h^=(uint64_t)(uint32_t)lits[i]; h*=1099511628211ULL; }
  return h;
}
static void hash_insert(int cid){
  uint64_t h=clause_hash(pool+coff[cid],clen[cid]);
  size_t b=h&(hsize-1);
  hnext[cid]=htable[b]; htable[b]=cid;
}
static int enqueue(int lit); static int propagate(size_t start); static size_t base_mark=0;
static int add_clause_raw(int*lits,int n){
  qsort(lits,n,sizeof(int),cmp_int);
  if(nc==nc_cap){ nc_cap=nc_cap?nc_cap*2:1<<16;
    coff=xrealloc(coff,nc_cap*sizeof(int)); clen=xrealloc(clen,nc_cap*sizeof(int));
    cdel=xrealloc(cdel,nc_cap); hnext=xrealloc(hnext,nc_cap*sizeof(int)); }
  if(pool_n+n>pool_cap){ pool_cap=(pool_n+n)*2+1024; pool=xrealloc(pool,pool_cap*sizeof(int)); spool=xrealloc(spool,pool_cap*sizeof(int)); }
  int cid=(int)nc++;
  coff[cid]=(int)pool_n; clen[cid]=n; cdel[cid]=0;
  memcpy(pool+pool_n,lits,n*sizeof(int)); memcpy(spool+pool_n,lits,n*sizeof(int)); pool_n+=n;
  /* choose watched lits not false under current assignment (proof-added
     clauses may have sorted-first lits already false at base level) */
  if(n>=1){
    int *c=pool+coff[cid];
    int first=-1,second=-1;
    for(int i=0;i<n;i++) if(lit_val(c[i])!=-1){ if(first<0) first=i; else {second=i;break;} }
    if(first<0){ base_conflict_flag=1; }
    else {
      int tmp=c[0]; c[0]=c[first]; c[first]=tmp;
      if(second>=0){ if(second==0) second=first; tmp=c[1]; c[1]=c[second]; c[second]=tmp; }
    }
    watch_add(pool[coff[cid]],cid);
    if(n>=2) watch_add(pool[coff[cid]+1],cid);
  }
  for(int i=0;i<n;i++){ WList*w=&occ[lit_idx(spool[coff[cid]+i])];
    if(w->n==w->cap){ w->cap=w->cap?w->cap*2:16; w->ids=xrealloc(w->ids,w->cap*sizeof(int)); }
    w->ids[w->n++]=cid; }
  hash_insert(cid);
  /* if clause is unit/conflicting under current (base) assignment,
     extend base UP closure */
  {
    int *c=pool+coff[cid]; int nonfalse=0, unit_lit=0;
    for(int i=0;i<n;i++){ if(lit_val(c[i])!=-1){ nonfalse++; unit_lit=c[i]; } }
    if(nonfalse==0) base_conflict_flag=1;
    else if(nonfalse==1 && lit_val(unit_lit)==0){
      size_t mark=trail_n;
      if(!enqueue(unit_lit) || propagate(mark)) base_conflict_flag=1;
      base_mark=trail_n;
    }
  }
  return cid;
}
static int enqueue(int lit){
  int v=abs(lit); signed char want=lit>0?1:-1;
  if(assign[v]) return assign[v]==want;
  assign[v]=want;
  if(trail_n==trail_cap){ trail_cap=trail_cap?trail_cap*2:1024; trail=xrealloc(trail,trail_cap*sizeof(int)); }
  trail[trail_n++]=lit;
  return 1;
}
/* propagate from trail index start; return 1 if conflict */
static int propagate(size_t start){
  size_t i=start;
  while(i<trail_n){
    int false_lit=-trail[i++]; /* literal that became false */
    WList*w=&watch[lit_idx(false_lit)];
    size_t j=0;
    while(j<w->n){
      int cid=w->ids[j];
      if(cdel[cid]){ w->ids[j]=w->ids[--w->n]; continue; }
      int *c=pool+coff[cid]; int n=clen[cid];
      if(n==1){
        if(lit_val(c[0])==-1) return 1;
        if(lit_val(c[0])==0 && !enqueue(c[0])) return 1;
        j++; continue;
      }
      /* ensure false watched lit is at position 1 */
      if(c[0]==false_lit){ c[0]=c[1]; c[1]=false_lit; }
      if(c[1]!=false_lit){ j++; continue; } /* stale watcher (moved) */
      if(lit_val(c[0])==1){ j++; continue; }
      int found=-1;
      for(int t=2;t<n;t++) if(lit_val(c[t])!=-1){ found=t; break; }
      if(found>=0){
        int tmp=c[1]; c[1]=c[found]; c[found]=tmp;
        watch_add(c[1],cid);
        w->ids[j]=w->ids[--w->n];
        continue;
      }
      if(lit_val(c[0])==-1) return 1;
      if(!enqueue(c[0])) return 1;
      j++;
    }
  }
  return 0;
}
static void undo(size_t mark){
  while(trail_n>mark){ int lit=trail[--trail_n]; assign[abs(lit)]=0; }
}
/* RUP: assume negations of lits, propagate, conflict? */
static int rup_check(int*lits,int n){
  size_t mark=trail_n;
  int conflict=0;
  for(int i=0;i<n;i++){
    if(!enqueue(-lits[i])){ conflict=1; break; }
  }
  if(!conflict) conflict=propagate(mark);
  undo(mark);
  return conflict;
}
static long rat_checks=0, rat_resolvents=0;
static int rat_check_pivot(int*lits,int n,int pivot){
  WList*w=&occ[lit_idx(-pivot)];
  int *res=NULL; size_t res_cap=0;
  for(size_t oi=0;oi<w->n;oi++){
    int cid=w->ids[oi];
    if(cdel[cid]) continue;
    int *d=spool+coff[cid]; int dn=clen[cid];
    seen_gen++;
    size_t rn=0; int taut=0;
    for(int i=1;i<n;i++){ int l=lits[i]; int v=abs(l);
      if(seen[v]==seen_gen*2+(l<0)) continue;
      if(seen[v]==seen_gen*2+(l>0)){ taut=1; break; }
      seen[v]=seen_gen*2+(l<0);
      if(rn==res_cap){ res_cap=res_cap?res_cap*2:256; res=xrealloc(res,res_cap*sizeof(int)); }
      res[rn++]=l; }
    if(taut) continue;
    for(int i=0;i<dn;i++){ int l=d[i]; if(l==-pivot) continue; int v=abs(l);
      if(seen[v]==seen_gen*2+(l<0)) continue;
      if(seen[v]==seen_gen*2+(l>0)){ taut=1; break; }
      seen[v]=seen_gen*2+(l<0);
      if(rn==res_cap){ res_cap=res_cap?res_cap*2:256; res=xrealloc(res,res_cap*sizeof(int)); }
      res[rn++]=l; }
    if(taut) continue;
    rat_resolvents++;
    if(!rup_check(res,(int)rn)){ free(res); return 0; }
  }
  free(res);
  rat_checks++;
  return 1;
}
static int rat_check(int*lits,int n){
  for(int i=0;i<n;i++){
    /* rotate pivot to front conceptually: rat_check_pivot uses lits[0] as excluded;
       emulate by swapping */
    int tmp=lits[0]; lits[0]=lits[i]; lits[i]=tmp;
    int ok=rat_check_pivot(lits,n,lits[0]);
    tmp=lits[0]; lits[0]=lits[i]; lits[i]=tmp;
    if(ok) return 1;
  }
  return 0;
}
static int delete_clause(int*lits,int n){
  qsort(lits,n,sizeof(int),cmp_int);
  uint64_t h=clause_hash(lits,n);
  size_t b=h&(hsize-1);
  int prev=-1;
  for(int cid=htable[b]; cid!=-1; cid=hnext[cid]){
    if(!cdel[cid] && clen[cid]==n &&
       memcmp(spool+coff[cid],lits,n*sizeof(int))==0){
      cdel[cid]=1;
      if(prev==-1) htable[b]=hnext[cid]; else hnext[prev]=hnext[cid];
      if(n==1){
        /* recompute base UP closure from active unit clauses */
        while(trail_n>0){ int lit=trail[--trail_n]; assign[abs(lit)]=0; }
        base_conflict_flag=0;
        for(size_t q=0;q<nc;q++) if(!cdel[q] && clen[q]==1){
          if(!enqueue(pool[coff[q]])) base_conflict_flag=1;
        }
        if(propagate(0)) base_conflict_flag=1;
        base_mark=trail_n;
      }
      return 1;
    }
    prev=cid;
  }
  return 0;
}
/* fast int scanner over FILE* */
static FILE*fin; static unsigned char buf[1<<20]; static size_t buf_n=0,buf_p=0;
static int next_ch(void){
  if(buf_p>=buf_n){ buf_n=fread(buf,1,sizeof buf,fin); buf_p=0; if(!buf_n) return EOF; }
  return buf[buf_p++];
}
/* read next token: returns 1 int, 2 'd', 0 EOF, 3 other-char-line skip handled by caller for CNF header */
static int read_tok(int*out){
  int ch;
  do{ ch=next_ch(); if(ch==EOF) return 0; }while(ch==' '||ch=='\n'||ch=='\r'||ch=='\t');
  if(ch=='d'){ *out=0; return 2; }
  int sign=1;
  if(ch=='-'){ sign=-1; ch=next_ch(); }
  if(ch<'0'||ch>'9'){ return 3; }
  long v=0;
  while(ch>='0'&&ch<='9'){ v=v*10+(ch-'0'); ch=next_ch(); }
  *out=(int)(sign*v);
  return 1;
}
int main(int argc,char**argv){
  if(argc!=3){ fprintf(stderr,"usage: drup_check cnf proof\n"); return 2; }
  /* CNF */
  fin=fopen(argv[1],"rb"); if(!fin){perror("cnf");return 2;}
  char line[4096];
  long nclauses_decl=0;
  while(fgets(line,sizeof line,fin)){
    if(line[0]=='c') continue;
    if(line[0]=='p'){ sscanf(line,"p cnf %d %ld",&nvars,&nclauses_decl); break; }
  }
  if(!nvars){ fprintf(stderr,"no header\n"); return 2; }
  assign=calloc(nvars+1,1);
  watch=calloc(2*(nvars+1)+2,sizeof(WList)); occ=calloc(2*(nvars+1)+2,sizeof(WList)); seen=calloc(nvars+1,sizeof(int));
  hsize=1; while(hsize<(size_t)(nclauses_decl*4+1024)) hsize<<=1;
  htable=xrealloc(NULL,hsize*sizeof(int));
  for(size_t i=0;i<hsize;i++) htable[i]=-1;
  int *lits=NULL; size_t lits_cap=0;
  long loaded=0;
  int tok, val; size_t ln=0;
  buf_n=buf_p=0;
  while((tok=read_tok(&val))==1){
    if(val==0){
      if(ln>lits_cap){} /* lits sized below */
      add_clause_raw(lits,(int)ln); loaded++; ln=0;
    }else{
      if(ln==lits_cap){ lits_cap=lits_cap?lits_cap*2:1024; lits=xrealloc(lits,lits_cap*sizeof(int)); }
      lits[ln++]=val;
    }
  }
  fclose(fin);
  fprintf(stderr,"loaded %ld clauses nvars=%d\n",loaded,nvars);
  /* level-0 units */
  for(size_t cid=0;cid<nc;cid++) if(clen[cid]==1){
    if(!enqueue(pool[coff[cid]])){ fprintf(stderr,"unit conflict at load\n"); }
  }
  int base_conflict=propagate(0)||base_conflict_flag;
  size_t base_trail=trail_n;
  fprintf(stderr,"base conflict=%d base_trail=%zu\n",base_conflict,base_trail);
  /* proof */
  fin=fopen(argv[2],"rb"); if(!fin){perror("proof");return 2;}
  buf_n=buf_p=0;
  long adds=0,dels=0,del_miss=0; int saw_empty=0; long lineno=0;
  while(1){
    tok=read_tok(&val);
    if(tok==0) break;
    int is_del=0;
    if(tok==2){ is_del=1; tok=read_tok(&val); if(tok!=1){fprintf(stderr,"bad proof after d\n");return 1;} }
    ln=0;
    while(val!=0){
      if(ln==lits_cap){ lits_cap=lits_cap?lits_cap*2:1024; lits=xrealloc(lits,lits_cap*sizeof(int)); }
      lits[ln++]=val;
      tok=read_tok(&val);
      if(tok!=1){ fprintf(stderr,"bad proof token line %ld\n",lineno); return 1; }
    }
    lineno++;
    if(is_del){
      dels++;
      if(!delete_clause(lits,(int)ln)) del_miss++;
    }else{
      adds++;
      if(ln==0) saw_empty=1;
      if(!base_conflict && !base_conflict_flag && !rup_check(lits,(int)ln) && !rat_check(lits,(int)ln)){
        printf("REJECT line %ld: not RUP/RAT len %zu dels=%ld del_miss=%ld adds=%ld\n",lineno,ln,dels,del_miss,adds);
        return 1;
      }
      if(ln>0) add_clause_raw(lits,(int)ln);
      if(adds%200000==0) fprintf(stderr,"adds %ld dels %ld trail %zu\n",adds,dels,trail_n);
    }
    if(saw_empty) break;
  }
  fclose(fin);
  printf("%s adds=%ld dels=%ld del_miss=%ld empty=%d clauses_db=%zu rat_clauses=%ld rat_resolvents=%ld\n",
         saw_empty?"ACCEPT":"REJECT(no empty clause)",adds,dels,del_miss,saw_empty,nc,rat_checks,rat_resolvents);
  return saw_empty?0:1;
}
