'use strict';
const STORAGE_KEY='moc-fashion-prototype-v1';
let db; try {db=JSON.parse(localStorage.getItem(STORAGE_KEY));} catch (_) {}
if(!db || db.version!==SEED.version) db=structuredClone(SEED);
let session=JSON.parse(sessionStorage.getItem('moc-session')||'null');
let pageState={}, app=document.getElementById('app'), modalReturnFocus=null;
const $=(q,root=document)=>root.querySelector(q);
const $$=(q,root=document)=>[...root.querySelectorAll(q)];
const esc=v=>String(v??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const money=n=>new Intl.NumberFormat('vi-VN').format(n||0)+'₫';
const date=v=>v?new Date(v).toLocaleDateString('vi-VN',{timeZone:'Asia/Ho_Chi_Minh'}):'—';
const today=()=>new Intl.DateTimeFormat('en-CA',{timeZone:'Asia/Ho_Chi_Minh',year:'numeric',month:'2-digit',day:'2-digit'}).format(new Date());
const now=()=>new Date().toISOString();
const uid=()=>Date.now()+Math.floor(Math.random()*1000);
const normalize=s=>String(s).normalize('NFD').replace(/[\u0300-\u036f]/g,'').replace(/đ/g,'d').toLowerCase();
const user=()=>session?db.users.find(u=>u.id===session.id):null;
const product=id=>db.products.find(p=>p.id===Number(id));
const cart=()=>{let u=user(); if(!u)return []; return db.carts[u.id]||(db.carts[u.id]=[])};
function save(){try{localStorage.setItem(STORAGE_KEY,JSON.stringify(db));return true;}catch(e){toast('Bộ nhớ trình duyệt đã đầy. Hãy dùng ảnh nhỏ hơn hoặc xuất dữ liệu trước.','error'); return false;}}
function icon(name,size=20){
 const paths={
 search:'<circle cx="10.5" cy="10.5" r="6.5"/><path d="m16 16 4 4"/>',
 user:'<circle cx="12" cy="8" r="4"/><path d="M4 21v-2a8 8 0 0 1 16 0v2"/>',
 bag:'<path d="M5 7h14l1 14H4L5 7Z"/><path d="M8 8V6a4 4 0 0 1 8 0v2"/>',
 heart:'<path d="M20.8 4.6a5.5 5.5 0 0 0-7.8 0L12 5.7l-1.1-1.1a5.5 5.5 0 0 0-7.8 7.8L12 21l8.8-8.6a5.5 5.5 0 0 0 0-7.8Z"/>',
 arrow:'<path d="M4 12h16m-6-6 6 6-6 6"/>',
 truck:'<path d="M1 4h13v13H1zM14 9h4l4 5v3h-8"/><circle cx="5" cy="18" r="3"/><circle cx="18" cy="18" r="3"/>',
 refresh:'<path d="M20 7v5h-5M4 17v-5h5"/><path d="M6 6a8 8 0 0 1 13 3M5 15a8 8 0 0 0 13 3"/>',
 leaf:'<path d="M20 3C8 1 1 8 5 16s18 4 15-13ZM5 19 16 8"/>',
 shield:'<path d="m12 2 9 4v7c0 6-9 9-9 9s-9-3-9-9V6l9-4Z"/><path d="m8 12 3 3 5-6"/>',
 chat:'<path d="M21 11a9 9 0 0 1-9 9H3l2-5a9 9 0 1 1 16-4Z"/><path d="M8 10h8m-8 4h5"/>',
 grid:'<rect x="3" y="3" width="7" height="7" rx="1"/><rect x="14" y="3" width="7" height="7" rx="1"/><rect x="3" y="14" width="7" height="7" rx="1"/><rect x="14" y="14" width="7" height="7" rx="1"/>',
 box:'<path d="m12 2 9 5v10l-9 5-9-5V7l9-5Zm0 10v10M3 7l9 5 9-5M7 4l10 6"/>',
 shirt:'<path d="m8 3-6 4 3 5 3-2v11h8V10l3 2 3-5-6-4a4 4 0 0 1-8 0Z"/>',
 users:'<circle cx="9" cy="8" r="4"/><path d="M1 21v-2a8 8 0 0 1 16 0v2m0-17a4 4 0 0 1 0 8m2 3a6 6 0 0 1 4 6"/>',
 ticket:'<path d="M3 4h18v5a3 3 0 0 0 0 6v5H3v-5a3 3 0 0 0 0-6V4Z"/><path d="M14 4v3m0 3v4m0 3v3"/>',
 chart:'<path d="M3 3v18h18M7 16v-5m5 5V6m5 10v-8"/>',
 star:'<path d="m12 2 3 6 7 1-5 5 1 7-6-3-6 3 1-7-5-5 7-1 3-6Z"/>',
 check:'<path d="m5 12 4 4L20 5"/><path d="M21 12v8H3V3h12"/>',
 logout:'<path d="M10 3H3v18h7m4-15 6 6-6 6m-7-6h13"/>',
 close:'<path d="m6 6 12 12M6 18 18 6"/>',
 plus:'<path d="M12 4v16M4 12h16"/>',
 minus:'<path d="M4 12h16"/>',
 edit:'<path d="m16 3 5 5-12 12H4v-5L16 3Z"/><path d="m13 6 5 5"/>',
 trash:'<path d="M3 6h18M9 6V3h6v3M5 6l1 15h12l1-15M10 10v7m4-7v7"/>',
 filter:'<path d="M3 5h18M6 12h12M10 19h4"/><circle cx="8" cy="5" r="2"/><circle cx="16" cy="12" r="2"/>',
 layers:'<path d="m12 2 10 5-10 5L2 7l10-5Zm-10 10 10 5 10-5M2 17l10 5 10-5"/>',
 chevron:'<path d="m9 5 7 7-7 7"/>',
 menu:'<path d="M3 5h18M3 12h18M3 19h18"/>',
 clock:'<circle cx="12" cy="12" r="9"/><path d="M12 7v6l4 2"/>',
 pin:'<path d="M20 10c0 6-8 12-8 12S4 16 4 10a8 8 0 1 1 16 0Z"/><circle cx="12" cy="10" r="3"/>',
 mail:'<rect x="2" y="4" width="20" height="16" rx="2"/><path d="m2 5 10 8L22 5"/>',
 phone:'<path d="m5 2 4 5-3 3a15 15 0 0 0 8 8l3-3 5 4c-2 8-18 1-20-11L5 2Z"/>',
 bell:'<path d="M5 16V9a7 7 0 0 1 14 0v7l2 3H3l2-3Zm5 6h4"/>',
 lock:'<rect x="4" y="10" width="16" height="12" rx="2"/><path d="M8 10V6a4 4 0 0 1 8 0v4"/>',
 download:'<path d="M12 2v13m-5-5 5 5 5-5M3 16v5h18v-5"/>',
 info:'<circle cx="12" cy="12" r="9"/><path d="M12 11v6m0-10v1"/>'
 };
 return '<svg width="'+size+'" height="'+size+'" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'+(paths[name]||paths.grid)+'</svg>';
}
const img=(p,cls='')=>'<img class="'+cls+'" src="/static/img/'+esc(p.image)+'" alt="'+esc(p.name)+'" loading="lazy">';
const btn=(label,action,cls='secondary',attrs='')=>'<button type="button" class="btn '+cls+'" data-action="'+action+'" '+attrs+'>'+label+'</button>';
const link=(label,url,cls='')=>'<a class="'+cls+'" href="'+url+'">'+label+'</a>';
const badge=(text)=>'<span class="badge '+(/Hoàn thành|thành công|Đã xử lý|active|Đang diễn ra/.test(text)?'success':/hủy|khóa|Hết|Thất bại|ended/.test(text)?'danger':/Chờ|Sắp|Đang đối soát/.test(text)?'warning':'neutral')+'">'+esc(text)+'</span>';
const empty=(title,desc='',url='/products/',label='Khám phá sản phẩm')=>'<div class="empty">'+icon('bag',40)+'<h2>'+title+'</h2><p>'+desc+'</p>'+(url?link(label,url,'btn primary'):'')+'</div>';
const crumbs=(text)=>'<div class="breadcrumb">'+link('Trang chủ','/')+'<span>/</span>'+text+'</div>';
function toast(message,type='success'){let t=$('#toast');t.textContent=message;t.className='show '+type;clearTimeout(window.toastTimer);window.toastTimer=setTimeout(()=>t.className='',4200);}
function modal(title,body,wide=false){
 modalReturnFocus=document.activeElement;
 $('#modal-root').innerHTML='<div class="modal-overlay"><section class="modal '+(wide?'wide':'')+'" role="dialog" aria-modal="true" aria-labelledby="modal-title"><div class="modal-head"><h2 id="modal-title">'+title+'</h2><button class="icon-btn" data-action="close-modal" aria-label="Đóng">'+icon('close')+'</button></div>'+body+'</section></div>';
 document.body.classList.add('modal-open');setTimeout(()=>$('.modal input,.modal select,.modal textarea,.modal button')?.focus(),0);
}
function closeModal(){$('#modal-root').innerHTML='';document.body.classList.remove('modal-open');modalReturnFocus?.focus();}
function confirmAction(title,text,fn){
 modal(title,'<p>'+esc(text)+'</p><div class="actions end">'+btn('Hủy','close-modal')+btn('Xác nhận','confirm-modal','primary')+'</div>');
 window.modalConfirm=fn;
}
function formError(form,message,name){let box=$('.form-error',form);if(box){box.textContent=message;box.hidden=false;}else toast(message,'error');if(name){form.elements[name]?.focus();form.elements[name]?.setAttribute('aria-invalid','true');}return false;}
function input(label,name,value='',type='text',attrs=''){return '<label class="field"><span>'+label+'</span><input name="'+name+'" type="'+type+'" value="'+esc(value)+'" '+attrs+'></label>';}
function select(label,name,options,value='',attrs=''){return '<label class="field"><span>'+label+'</span><select name="'+name+'" '+attrs+'>'+options.map(o=>{let a=Array.isArray(o)?o:[o,o];return '<option value="'+esc(a[0])+'" '+(String(a[0])===String(value)?'selected':'')+'>'+esc(a[1])+'</option>'}).join('')+'</select></label>';}
const textarea=(label,name,value='',attrs='')=>'<label class="field"><span>'+label+'</span><textarea name="'+name+'" '+attrs+'>'+esc(value)+'</textarea></label>';
const errors='<p class="form-error" role="alert" hidden></p>';
function navigate(url){history.pushState({},'',url);pageState={};closeModal();render();window.scrollTo(0,0);}
function authGuard(roles=['customer']){let u=user(); if(!u || u.status!=='active'){if(u){session=null;sessionStorage.removeItem('moc-session');}sessionStorage.setItem('moc-next',location.pathname+location.search);history.replaceState({},'','/login/');return false;} if(!roles.includes(session.role))return false; return true;}
function promoState(p){if(p.status==='ended'||p.end<today())return 'Đã kết thúc';if(p.status==='paused')return 'Tạm dừng';if(p.start>today())return 'Sắp diễn ra';return 'Đang diễn ra';}
function selectedItems(){return cart().filter(i=>i.selected).map(i=>({...i,p:product(i.id)}));}
function subtotal(items){return items.reduce((s,i)=>s+(i.p?.price??i.price)*i.qty,0);}
function discountFor(code,items){let p=db.promotions.find(p=>p.code.toUpperCase()===String(code).toUpperCase());if(!p)return {error:'Mã giảm giá không tồn tại.'};if(promoState(p)!=='Đang diễn ra')return {error:'Mã chưa bắt đầu, đã hết hạn hoặc đang tạm dừng.'};if(p.used>=p.quantity)return {error:'Mã đã hết lượt sử dụng.'};let amount=subtotal(items.filter(i=>p.product==='all'||Number(p.product)===i.id));if(amount<p.min)return {error:'Giá trị hàng đủ điều kiện cần từ '+money(p.min)+'.'};if(!amount)return {error:'Sản phẩm không thuộc chương trình này.'};return {amount:Math.min(amount,p.type==='percent'?Math.min(amount*p.value/100,p.cap||Infinity):p.value),promo:p};}
function addCart(id,qty=1,size,color){
 let p=product(id);if(!authGuard()){if(!user()){sessionStorage.setItem('moc-pending-cart',JSON.stringify({id,qty,size,color}));navigate('/login/');}else toast('Hãy dùng tài khoản Khách hàng để mua sắm.','error');return;}
 if(!p?.active||p.stock<=0)return toast('Sản phẩm hiện không còn hàng.','error');
 let list=cart(), all=list.filter(i=>i.id===p.id).reduce((s,i)=>s+i.qty,0), n=Math.min(qty,p.stock-all);
 if(n<=0)return toast('Giỏ đã có số lượng tối đa còn trong kho.','error');
 size=size||p.sizes[0];color=color||p.colors[0];if(!p.sizes.includes(size)||!p.colors.includes(color))return toast('Màu hoặc kích thước không còn khả dụng. Vui lòng chọn lại.','error');let item=list.find(i=>i.id===p.id&&i.size===size&&i.color===color);
 if(item)item.qty+=n;else list.push({id:p.id,qty:n,size,color,selected:true,price:p.price});
 save();render();toast(n<qty?'Đã thêm số lượng tối đa còn trong kho.':'Đã thêm vào giỏ hàng.');
}
function exportFile(name,text,type='text/plain'){const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([text],{type}));a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1000);}
function header(){
 let u=user(), count=cart().reduce((s,i)=>s+i.qty,0),path=location.pathname;
 return '<div class="announcement"><div class="container"><span>EVERYDAY, NATURALLY.</span><span>Miễn phí vận chuyển cho đơn từ 799.000₫ '+icon('arrow',14)+'</span><a href="/contact/">Chúng mình luôn ở đây</a></div></div>'+
 '<header class="site-header"><div class="container header-main"><a class="brand" href="/" aria-label="MỘC trang chủ">mộc<span>FASHION STUDIO</span></a><form class="header-search" data-form="search"><input aria-label="Tìm kiếm sản phẩm" name="q" placeholder="Bạn đang tìm điều gì?" value="'+esc(new URLSearchParams(location.search).get('q')||'')+'"><button aria-label="Tìm kiếm">'+icon('search')+'</button></form><div class="header-actions"><a href="/contact/" class="contact-mini">'+icon('phone')+'<span>Tư vấn cùng MỘC<small>1900 6868</small></span></a><a href="'+(u?'/account/':'/login/')+'" class="account-link">'+icon('user',23)+'<span>'+(u?esc(u.name.split(' ').slice(-2).join(' ')):'Tài khoản')+'<small>'+(u?ROLE_NAMES[session.role]:'Đăng nhập / Đăng ký')+'</small></span></a><a class="cart-link" href="/cart/" aria-label="Giỏ hàng, '+count+' sản phẩm">'+icon('bag',24)+'<b>'+count+'</b></a></div></div><nav class="main-nav container" aria-label="Điều hướng chính">'+[['Trang chủ','/'],['Sản phẩm','/products/'],['Bộ sưu tập mới','/products/?collection=new'],['Khuyến mãi','/promotions/'],['Câu chuyện MỘC','/#story'],['Liên hệ tư vấn','/contact/']].map(([l,h])=>link(l,h,(path===h?'active ':'')+(l==='Khuyến mãi'?'sale-nav':''))).join('')+'<span class="nav-note">'+icon('leaf',15)+' Đẹp từ những điều giản dị</span></nav></header>';
}
function footer(){return '<footer><div class="container footer-grid"><div><a class="brand" href="/">mộc<span>FASHION STUDIO</span></a><p>Ít hơn, nhưng là chính mình hơn.<br>Thời trang tối giản cho mỗi ngày có ý nghĩa.</p><span class="eyebrow">EVERYDAY, NATURALLY.</span></div><div><h4>Khám phá MỘC</h4><a href="/products/">Tất cả sản phẩm</a><a href="/promotions/">Ưu đãi dành cho bạn</a><a href="/#story">Câu chuyện thương hiệu</a></div><div><h4>Chăm sóc khách hàng</h4><a href="/contact/?topic=Giao%20hàng">Chính sách giao hàng</a><a href="/contact/?topic=Đổi%20trả">Đổi trả trong 7 ngày</a><a href="/contact/?topic=Kích%20thước">Hướng dẫn chọn kích thước</a><a href="/account/orders/">Đơn mua của tôi</a></div><div><h4>Kết nối với chúng mình</h4><p>1900 6868<br>hello@moc.example<br>Thứ 2 – Chủ nhật · 8:30 – 21:00</p><a href="/login/?area=manage">Không gian quản lý '+icon('arrow',14)+'</a></div></div><div class="container footer-bottom"><span>© 2026 MỘC Fashion Studio</span><span>Bản phác thảo giao diện · Dữ liệu minh họa</span></div></footer>';}
function prototypeButton(){return '<button class="prototype-pill" data-action="demo-guide">'+icon('info',16)+' Bản mẫu tương tác</button>';}
function denied(){return empty('Bạn không có quyền truy cập','Hãy đăng nhập bằng tài khoản có vai trò phù hợp.','/login/','Đổi tài khoản');}
function render(){
 if(session&&!user()){session=null;sessionStorage.removeItem('moc-session');}
 let path=location.pathname, body='',title='MỘC — Everyday, naturally.';
 let isManage=path.startsWith('/manage');
 if(isManage){app.innerHTML=renderManagement()+prototypeButton();return;}
 if((path.startsWith('/account')||/^\/(cart|checkout|payment|order-success)/.test(path))&&!authGuard()){if(location.pathname==='/login/')path='/login/';else {app.innerHTML=header()+'<main id="main" class="container">'+denied()+'</main>'+footer()+prototypeButton();return;}}
 if(path==='/') body=homePage();
 else if(path==='/products/') body=productsPage();
 else if(path.startsWith('/product/'))body=productPage(Number(path.split('/')[2]));
 else if(path==='/promotions/')body=promotionsPage();
 else if(path==='/contact/')body=contactPage();
 else if(['/login/','/register/','/verify/','/forgot-password/','/reset-password/'].includes(path))body=authPage(path);
 else if(path==='/cart/')body=cartPage();
 else if(path==='/checkout/')body=checkoutPage();
 else if(path.startsWith('/payment/'))body=paymentPage(path.split('/')[2]);
 else if(path.startsWith('/order-success/'))body=successPage(path.split('/')[2]);
 else if(path.startsWith('/account'))body=accountPage(path);
 else body=empty('Trang chưa có trong bản mẫu');
 app.innerHTML=header()+'<main id="main">'+body+'</main>'+footer()+prototypeButton();
 document.title=title;
 if(location.hash)setTimeout(()=>$(location.hash)?.scrollIntoView(),60);
}
window.addEventListener('popstate',()=>{pageState={};closeModal();render();});
window.addEventListener('storage',e=>{if(e.key===STORAGE_KEY&&e.newValue){db=JSON.parse(e.newValue);render();}});
document.addEventListener('keydown',e=>{
 if(e.key==='Escape')closeModal();
 if(e.key==='Tab'&&$('.modal')){const f=$$('button,a,input,textarea,select',[...$$('.modal')][0]).filter(x=>!x.disabled);if(!f.length)return;let a=f[0],b=f.at(-1);if(e.shiftKey&&document.activeElement===a){e.preventDefault();b.focus();}else if(!e.shiftKey&&document.activeElement===b){e.preventDefault();a.focus();}}
});
