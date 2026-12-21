/* Tương tác minh họa giữa các màn hình. Không gọi API nghiệp vụ. */
function strongPassword(p){return p.length>=8&&/[a-z]/.test(p)&&/[A-Z]/.test(p)&&/\d/.test(p)&&/[^A-Za-z0-9]/.test(p);}
function validContact(c){return /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(c)||/^0\d{9}$/.test(c);}
async function readImage(file){if(!file?.size)return '';if(!['image/jpeg','image/png','image/webp'].includes(file.type)||file.size>2*1024*1024)throw new Error('Ảnh phải là JPG, PNG hoặc WEBP và không vượt quá 2 MB.');return await new Promise((resolve,reject)=>{let r=new FileReader();r.onload=()=>resolve(r.result);r.onerror=()=>reject(new Error('Không đọc được tệp ảnh.'));r.readAsDataURL(file);});}
function getOrder(id){return db.orders.find(o=>o.id===id);}
function setOrderState(o,status,note=''){o.status=status;o.history.push({status,date:now(),note});}
function releaseOrderStock(o){if(o.stockReleased)return;o.items.forEach(i=>{let p=product(i.id);if(p)p.stock+=i.qty;});o.stockReleased=true;}
function managementCan(action){
 const groups={
 admin:['product-form','delete-product','category-form','delete-category','user-form','toggle-user','delete-user','reset-user','promotion-form','toggle-promotion','end-promotion','delete-promotion'],
 staff:['manage-order-detail','advance-order','approve-cancel','reject-cancel','delivery-failed','return-order','incident-order','inventory-form','support-detail'],
 manager:['task-form','cancel-task','feedback-detail','feedback-ticket','export-report']
 };
 let role=session?.role,required=Object.entries(groups).find(([,a])=>a.includes(action))?.[0];
 return !required||role===required||role==='admin'&&required==='staff';
}
function openAddress(id){let a=user().addresses.find(a=>a.id===Number(id))||{};modal(a.id?'Chỉnh sửa địa chỉ':'Thêm địa chỉ nhận hàng','<form data-form="address" data-id="'+(a.id||'')+'">'+input('Họ và tên *','name',a.name||user().name,'text','required')+input('Số điện thoại *','phone',a.phone||user().phone,'tel','required pattern="0[0-9]{9}"')+textarea('Địa chỉ đầy đủ *','address',a.address||'','required minlength="10"')+'<label class="check-label"><input type="checkbox" name="default" '+(a.default?'checked':'')+'> Đặt làm địa chỉ mặc định</label>'+errors+'<div class="actions end">'+btn('Hủy','close-modal')+'<button class="btn primary">Lưu địa chỉ</button></div></form>');}
function openReview(orderId,productId,reviewId){
 let r=db.reviews.find(r=>r.id===Number(reviewId)),o=ownOrder(orderId||r?.orderId),pid=Number(productId||r?.productId);
 if(!o||o.status!=='Hoàn thành'||!o.items.some(i=>i.id===pid)||r&&r.userId!==user().id)return toast('Bạn chưa đủ điều kiện đánh giá sản phẩm này.','error');
 r=r||db.reviews.find(x=>x.userId===user().id&&x.orderId===o.id&&x.productId===pid);
 if(r&&Date.now()-new Date(r.date)>30*864e5)return toast('Đã hết thời hạn chỉnh sửa đánh giá (30 ngày).','error');
 modal(r?'Chỉnh sửa đánh giá':'Chia sẻ trải nghiệm của bạn','<form data-form="review" data-id="'+(r?.id||'')+'" data-order="'+o.id+'" data-product="'+pid+'"><p>'+esc(product(pid)?.name||o.items.find(i=>i.id===pid).name)+'</p><fieldset class="star-picker"><legend>Bạn chấm thiết kế này bao nhiêu sao?</legend>'+[1,2,3,4,5].map(n=>'<label><input type="radio" name="stars" value="'+n+'" '+((r?.stars||5)===n?'checked':'')+' required><span>'+n+' ★</span></label>').join('')+'</fieldset>'+textarea('Nhận xét của bạn *','content',r?.content||'','required minlength="10" maxlength="1000"')+input('Thêm ảnh (JPG, PNG, WEBP · tối đa 2 MB)','image','','file','accept="image/jpeg,image/png,image/webp"')+(r?.image?'<label class="check-label"><input type="checkbox" name="removeImage"> Gỡ ảnh hiện tại</label>':'')+errors+'<div class="actions end">'+btn('Hủy','close-modal')+'<button class="btn primary">'+(r?'Lưu thay đổi':'Gửi đánh giá')+'</button></div></form>');
}
function openProduct(id){
 let p=product(id)||{};
 modal(p.id?'Chỉnh sửa sản phẩm':'Thêm thiết kế mới','<form data-form="product" data-id="'+(p.id||'')+'">'+input('Tên sản phẩm *','name',p.name||'','text','required maxlength="120"')+'<div class="form-grid">'+select('Danh mục *','category',db.categories,p.category||db.categories[0],'required')+select('Thương hiệu','brand',['MỘC Studio','MỘC Basics'],p.brand||'MỘC Studio')+input('Giá bán (₫) *','price',p.price??'','number','min="1" step="1000" required')+input('Giá gốc (0 nếu không có)','old',p.old||0,'number','min="0" step="1000"')+input('Tồn khả dụng *','stock',p.stock??0,'number','min="0" step="1" required')+select('Nhãn sản phẩm','tag',[['','Không có'],'MỚI','BÁN CHẠY'],p.tag||'')+'</div>'+input('Màu sắc (ngăn cách bằng dấu phẩy) *','colors',p.colors?.join(', ')||'Kem, Đen','text','required')+input('Kích thước (ngăn cách bằng dấu phẩy) *','sizes',p.sizes?.join(', ')||'S, M, L','text','required')+textarea('Mô tả *','description',p.description||'','required maxlength="2000"')+input('Ảnh sản phẩm (JPG, PNG, WEBP · tối đa 2 MB)','image','','file','accept="image/jpeg,image/png,image/webp"')+(!p.id?'<p class="help">Nếu chưa chọn ảnh, sử dụng ảnh minh họa mặc định.</p>':'')+'<label class="check-label"><input name="active" type="checkbox" '+(p.active!==false?'checked':'')+'> Hiển thị tại cửa hàng</label>'+errors+'<div class="actions end">'+btn('Hủy','close-modal')+'<button class="btn primary">Lưu sản phẩm</button></div></form>',true);
}
function openUser(id){
 let u=db.users.find(u=>u.id===Number(id))||{};
 modal(u.id?'Thông tin & phân quyền':'Tạo tài khoản','<form data-form="user" data-id="'+(u.id||'')+'">'+input('Họ và tên *','name',u.name||'','text','required')+'<div class="form-grid">'+input('Email *','email',u.email||'','email','required')+input('Số điện thoại *','phone',u.phone||'','tel','required pattern="0[0-9]{9}"')+select('Vai trò *','role',Object.entries(ROLE_NAMES),u.role||'staff')+select('Trạng thái *','status',[['active','Hoạt động'],['locked','Bị khóa']],u.status||'active')+'</div>'+(!u.id?input('Mật khẩu ban đầu *','password','','password','required minlength="8"'):'<p class="notice">Thay đổi vai trò có hiệu lực ở lần đăng nhập kế tiếp.</p>')+errors+'<div class="actions end">'+btn('Hủy','close-modal')+'<button class="btn primary">Lưu tài khoản</button></div></form>');
}
function openPromotion(id){
 let p=db.promotions.find(p=>p.id===Number(id))||{};
 modal(p.id?'Chỉnh sửa ưu đãi':'Tạo chương trình khuyến mãi','<form data-form="promotion" data-id="'+(p.id||'')+'">'+input('Tên chương trình *','name',p.name||'','text','required')+'<div class="form-grid">'+input('Mã ưu đãi *','code',p.code||'','text','required pattern="[A-Za-z0-9]{3,20}"')+select('Hình thức giảm','type',[['percent','Theo phần trăm (%)'],['amount','Theo số tiền (₫)']],p.type||'percent')+input('Mức giảm *','value',p.value||10,'number','min="1" required')+input('Đơn / hàng đủ điều kiện từ (₫)','min',p.min||0,'number','min="0" required')+input('Giảm tối đa (₫, cho mức %)','cap',p.cap||100000,'number','min="1" required')+input('Tổng số lượt sử dụng *','quantity',p.quantity||100,'number','min="1" step="1" required')+input('Bắt đầu *','start',p.start||today(),'date','required')+input('Kết thúc *','end',p.end||today(),'date','required')+'</div>'+select('Phạm vi áp dụng','product',[['all','Toàn bộ sản phẩm'],...db.products.map(p=>[p.id,p.name])],p.product||'all')+select('Trạng thái','status',[['active','Kích hoạt theo thời gian'],['paused','Tạm dừng'],['ended','Đã kết thúc']],p.status||'active')+errors+'<div class="actions end">'+btn('Hủy','close-modal')+'<button class="btn primary">Lưu chương trình</button></div></form>',true);
}
function openInventory(id){let p=product(id);modal('Cập nhật tồn kho','<form data-form="inventory" data-id="'+p.id+'"><p><b>'+esc(p.name)+'</b> · Khả dụng: '+p.stock+'</p>'+select('Loại thao tác','type',['Nhập kho','Xuất kho','Điều chỉnh sau kiểm kê'])+input('Số lượng *','quantity','','number','min="0" step="1" required')+textarea('Lý do / ghi chú *','note','','required minlength="5" maxlength="500"')+'<p class="help">Điều chỉnh sau kiểm kê: nhập số tồn khả dụng mới. Số hàng đang giữ cho đơn được quản lý riêng.</p>'+errors+'<div class="actions end">'+btn('Hủy','close-modal')+'<button class="btn primary">Lưu thay đổi</button></div></form>');}
function openTask(id){
 let t=db.tasks.find(t=>t.id===Number(id))||{},staff=db.users.filter(u=>['staff','admin'].includes(u.role)&&u.status==='active');
 modal(t.id?'Chi tiết công việc':'Giao một công việc mới','<form data-form="task" data-id="'+(t.id||'')+'">'+input('Tên công việc *','name',t.name||'','text','required maxlength="120"')+textarea('Nội dung *','content',t.content||'','required maxlength="1500"')+select('Nhân viên phụ trách *','assignee',staff.map(u=>[u.id,u.name]),t.assignee||staff[0]?.id,'required')+'<div class="form-grid">'+input('Thời hạn *','due',t.due||today(),'date','required')+select('Mức ưu tiên','priority',['Bình thường','Cao'],t.priority||'Bình thường')+'</div>'+(t.id?select('Trạng thái','status',['Chưa thực hiện','Đang thực hiện','Hoàn thành','Đã hủy'],t.status):'')+errors+'<div class="actions end">'+(t.id&&t.status!=='Đã hủy'?btn('Hủy công việc','cancel-task','text-btn danger-text','data-id="'+t.id+'"'):'')+btn('Đóng','close-modal')+'<button class="btn primary">Lưu công việc</button></div></form>');
}
function openTicket(id,customer=false,readonly=false){
 let t=db.tickets.find(t=>t.id===id);if(!t||customer&&t.userId!==user()?.id)return toast('Yêu cầu không thuộc tài khoản của bạn.','error');
 modal('#'+t.id+' · '+esc(t.subject),'<div class="row-between"><b>'+esc(t.name)+'</b>'+badge(t.status)+'</div><small>'+esc(t.contact)+' · '+date(t.date)+'</small><div class="ticket-original">'+esc(t.content)+'</div><div class="ticket-history">'+t.messages.map(m=>'<div class="message '+(m.customer?'customer':'')+'"><b>'+esc(m.author)+'</b><small>'+date(m.date)+'</small><p>'+esc(m.content)+'</p></div>').join('')+'</div>'+(!readonly?'<form data-form="ticket-reply" data-id="'+id+'" data-customer="'+customer+'">'+textarea(customer?'Bổ sung thông tin':'Nội dung phản hồi *','content','','required minlength="5" maxlength="2000"')+(!customer?select('Trạng thái sau phản hồi','status',['Đang xử lý','Đã xử lý','Chuyển cấp trên'],t.status==='Chờ xử lý'?'Đang xử lý':t.status):'')+errors+'<div class="actions end">'+btn('Đóng','close-modal')+'<button class="btn primary">Gửi phản hồi</button></div></form>':'<p class="notice">Quản lý xem nội dung phản hồi ở chế độ chỉ đọc.</p>'),true);
}
function reasonForm(title,form,id,label='Lý do *'){modal(title,'<form data-form="'+form+'" data-id="'+id+'">'+textarea(label,'reason','','required minlength="5" maxlength="500"')+errors+'<div class="actions end">'+btn('Hủy','close-modal')+'<button class="btn primary">Xác nhận</button></div></form>');}
function demoGuide(){modal('Cùng khám phá bản mẫu MỘC','<p>Project Django phục vụ HTML/CSS/JavaScript. Mọi thay đổi nằm trong trình duyệt này; không gửi email, OTP hoặc thanh toán thật.</p><div class="demo-role-grid">'+Object.entries(ROLE_NAMES).map(([r,n])=>'<a href="/login/?role='+r+'" class="panel"><b>'+n+'</b><small>'+db.users.find(u=>u.id===({customer:1,staff:2,manager:3,admin:4}[r]))?.email+'</small></a>').join('')+'</div><p>Mật khẩu dùng thử: <b>Moc@12345</b> · OTP: <b>123456</b></p><ol><li>Khách hàng: chọn sản phẩm → giỏ → đặt hàng → theo dõi / yêu cầu hủy.</li><li>Nhân viên: tiếp nhận đơn, cập nhật tiến độ, duyệt hủy, điều chỉnh kho, trả lời tư vấn.</li><li>Admin: sản phẩm, danh mục, tài khoản, chương trình khuyến mãi.</li><li>Quản lý: báo cáo, phân công và xem phản hồi khách hàng.</li></ol><p class="help">Đăng xuất rồi đăng nhập bằng vai trò khác để thấy dữ liệu liên thông. Hai tab cùng trình duyệt cũng đồng bộ thay đổi, với phiên đăng nhập riêng theo tab.</p><div class="actions">'+btn('Xuất dữ liệu minh họa','export-demo','secondary')+btn('Khôi phục dữ liệu ban đầu','reset-demo','text-btn danger-text')+'</div>',true);}
document.addEventListener('click',async e=>{
 let a=e.target.closest('a');
 if(a&&a.origin===location.origin&&!a.hasAttribute('download')&&!a.target&&!e.ctrlKey&&!e.metaKey){
   e.preventDefault(); if(a.pathname===location.pathname&&a.search===location.search&&a.hash){$(a.hash)?.scrollIntoView({behavior:'smooth'});history.replaceState({},'',a.href);return;}navigate(a.pathname+a.search+a.hash);return;
 }
 let b=e.target.closest('[data-action]');if(!b||b.disabled)return;let action=b.dataset.action,id=b.dataset.id;
 if(!managementCan(action))return toast('Vai trò hiện tại không có quyền thực hiện thao tác.','error');
 switch(action){
 case 'close-modal':closeModal();break;
 case 'confirm-modal':{let fn=window.modalConfirm;window.modalConfirm=null;closeModal();fn?.();break;}
 case 'demo-guide':demoGuide();break;
 case 'export-demo':exportFile('moc-du-lieu-minh-hoa.json',JSON.stringify(db,null,2),'application/json');break;
 case 'reset-demo':confirmAction('Khôi phục dữ liệu minh họa','Các thay đổi của bản mẫu trong trình duyệt này sẽ được đưa về dữ liệu ban đầu.',()=>{db=structuredClone(SEED);save();session=null;sessionStorage.clear();navigate('/');toast('Đã khôi phục bản mẫu.');});break;
 case 'fill-login':{let u=db.users.find(u=>u.id===({customer:1,staff:2,manager:3,admin:4}[b.dataset.role]));let f=$('form[data-form="login"]');f.elements.identifier.value=u.email;f.elements.password.value='Moc@12345';f.elements.identifier.focus();break;}
 case 'logout':session=null;sessionStorage.removeItem('moc-session');pageState={};navigate('/login/');toast('Đã đăng xuất.');break;
 case 'refresh-page':pageState={};render();break;
 case 'size-guide':modal('Chọn size thật vừa bạn',table(['Size','Vòng ngực (cm)','Vòng eo (cm)','Gợi ý cân nặng'],[['S','80–84','62–66','40–48 kg'],['M','85–89','67–71','49–55 kg'],['L','90–94','72–76','56–62 kg'],['XL','95–100','77–82','63–70 kg']])+'<p class="help">Bảng kích thước tham khảo. Liên hệ MỘC để được tư vấn theo số đo và phom sản phẩm.</p>'+link('Nhờ MỘC tư vấn','/contact/','btn primary'));break;
 case 'quick-view':{let p=product(id);modal('Một thiết kế bạn có thể yêu','<div class="quick-product">'+img(p)+'<div><span class="eyebrow">'+esc(p.category)+'</span><h2>'+esc(p.name)+'</h2><h3>'+money(p.price)+'</h3><p>'+esc(p.description)+'</p>'+badge(p.stock?'Còn '+p.stock+' sản phẩm':'Hết hàng')+link('Xem chi tiết & chọn kích thước '+icon('arrow',16),'/product/'+p.id+'/','btn primary')+'</div></div>',true);break;}
 case 'copy-code':{let code=b.dataset.code;try{await navigator.clipboard.writeText(code);toast('Đã sao chép mã '+code);}catch(_){modal('Mã ưu đãi của bạn','<p>Nhập <b>'+esc(code)+'</b> tại bước đặt hàng.</p>');}break;}
 case 'home-tab':{let list=db.products.filter(p=>p.active&&(b.dataset.tab==='new'?p.tag==='MỚI':b.dataset.tab==='basic'?p.brand==='MỘC Basics':true)).slice(0,4);$('#home-products').innerHTML=list.map(productCard).join('');$$('.tabs.compact button').forEach(x=>x.classList.toggle('active',x===b));break;}
 case 'cart-qty':{let i=cart()[Number(b.dataset.index)],p=product(i.id);if(!p?.active||p.stock===0)return toast('Sản phẩm không còn khả dụng.','error');let others=cart().filter(x=>x.id===i.id&&x!==i).reduce((s,x)=>s+x.qty,0),qty=i.qty+Number(b.dataset.delta);if(qty<1)return;if(qty+others>p.stock){toast('Chỉ còn '+p.stock+' sản phẩm trong kho.','error');return;}i.qty=qty;save();render();break;}
 case 'remove-cart':confirmAction('Xóa khỏi giỏ hàng?','Bạn có thể thêm lại sản phẩm bất cứ lúc nào.',()=>{cart().splice(Number(b.dataset.index),1);save();render();toast('Đã xóa khỏi giỏ.');});break;
 case 'apply-coupon':{let f=b.closest('form'),d=Object.fromEntries(new FormData(f)),res=discountFor(d.coupon.trim(),selectedItems());if(res.error){formError(f,res.error,'coupon');return;}pageState.checkout=d;pageState.coupon=res.promo.code;pageState.discount=res.amount;render();toast('Đã áp dụng mã '+res.promo.code);break;}
 case 'resend-otp':{let p=JSON.parse(sessionStorage.getItem('moc-otp')||'null');if(!p)return toast('Hãy đăng ký tài khoản trước.','error');p.expires=Date.now()+300000;sessionStorage.setItem('moc-otp',JSON.stringify(p));toast('Đã tạo lại OTP mô phỏng: 123456.');break;}
 case 'resend-reset':{let p=JSON.parse(sessionStorage.getItem('moc-reset')||'null');if(!p)return navigate('/forgot-password/');p.expires=Date.now()+300000;sessionStorage.setItem('moc-reset',JSON.stringify(p));toast('OTP mô phỏng mới: 123456.');break;}
 case 'order-filter':pageState.orderStatus=b.dataset.status;render();break;
 case 'address-form':openAddress(id);break;
 case 'default-address':user().addresses.forEach(a=>a.default=a.id===Number(id));save();render();toast('Đã đặt địa chỉ mặc định.');break;
 case 'delete-address':confirmAction('Xóa địa chỉ?','Địa chỉ này sẽ được gỡ khỏi sổ địa chỉ.',()=>{let u=user();u.addresses=u.addresses.filter(a=>a.id!==Number(id));if(u.addresses.length&&!u.addresses.some(a=>a.default))u.addresses[0].default=true;save();render();});break;
 case 'cancel-request':{let o=ownOrder(id);if(!o||!['Chờ thanh toán','Chờ xác nhận','Đang xử lý'].includes(o.status)||o.cancel?.status==='Chờ xử lý')return toast('Đơn không đủ điều kiện yêu cầu hủy.','error');reasonForm('Gửi yêu cầu hủy đơn #'+id,'cancel-request',id);break;}
 case 'receive-order':confirmAction('Bạn đã nhận đủ hàng?','Xác nhận nhận hàng để hoàn thành đơn và chia sẻ đánh giá.',()=>{let o=ownOrder(id);if(o?.status!=='Giao thành công')return toast('Trạng thái đơn đã thay đổi.','error');o.paid=true;setOrderState(o,'Hoàn thành','Khách hàng đã xác nhận nhận hàng');save();render();toast('Cảm ơn bạn đã chọn MỘC.');});break;
 case 'reorder':{let o=ownOrder(id);if(!o)return;let added=0;for(let i of o.items){let p=product(i.id);if(p?.active&&p.stock>0){let all=cart().filter(x=>x.id===p.id).reduce((s,x)=>s+x.qty,0),n=Math.min(i.qty,p.stock-all);if(n>0){let existing=cart().find(x=>x.id===i.id&&x.color===i.color&&x.size===i.size);if(existing)existing.qty+=n;else cart().push({id:i.id,qty:n,color:p.colors.includes(i.color)?i.color:p.colors[0],size:p.sizes.includes(i.size)?i.size:p.sizes[0],price:p.price,selected:true});added+=n;}}}save();navigate('/cart/');toast(added?'Đã thêm '+added+' sản phẩm còn khả dụng vào giỏ.':'Các sản phẩm đã hết hàng hoặc ngừng bán.',added?'success':'error');break;}
 case 'review-form':openReview(b.dataset.order,b.dataset.product);break;
 case 'edit-review':openReview(null,null,id);break;
 case 'delete-review':{let r=db.reviews.find(r=>r.id===Number(id));if(!r||r.userId!==user()?.id||Date.now()-new Date(r.date)>30*864e5)return toast('Không đủ điều kiện xóa đánh giá.','error');confirmAction('Xóa đánh giá?','Đánh giá sẽ được gỡ khỏi trang sản phẩm và phản hồi khách hàng.',()=>{db.reviews=db.reviews.filter(x=>x.id!==r.id);save();render();toast('Đã xóa đánh giá.');});break;}
 case 'customer-ticket':openTicket(id,true);break;
 case 'reset-filter':pageState={};render();break;
 case 'manage-order-tab':pageState.cancelOnly=b.dataset.value==='cancel';render();break;
 case 'manage-order-detail':{let o=getOrder(id);if(o)modal('Chi tiết đơn #'+o.id,orderDetail(o,true),true);break;}
 case 'advance-order':{let o=getOrder(id),next={'Chờ xác nhận':'Đang xử lý','Đang xử lý':'Đang giao','Đang giao':'Giao thành công','Giao thất bại':'Đang giao'};if(!o||next[o.status]!==b.dataset.status||o.cancel?.status==='Chờ xử lý'||o.payment!=='COD'&&!o.paid)return toast('Đơn chưa đủ điều kiện. Hãy kiểm tra thanh toán hoặc yêu cầu hủy.','error');confirmAction('Cập nhật đơn #'+id,'Chuyển đơn sang trạng thái '+b.dataset.status+'?',()=>{setOrderState(o,b.dataset.status,'Cập nhật bởi '+user().name);if(o.status==='Giao thành công'&&o.payment==='COD')o.paid=true;save();render();toast('Đã cập nhật trạng thái đơn.');});break;}
 case 'approve-cancel':{let o=getOrder(id);if(!o||o.cancel?.status!=='Chờ xử lý'||!['Chờ thanh toán','Chờ xác nhận','Đang xử lý'].includes(o.status))return toast('Không đủ điều kiện duyệt hủy.','error');confirmAction('Chấp nhận hủy đơn #'+id,'Hàng đã giữ sẽ được giải phóng. Đơn đã thanh toán được ghi nhận yêu cầu hoàn tiền.',()=>{o.cancel.status='Đã chấp nhận';o.cancel.reply='Đã duyệt bởi '+user().name;setOrderState(o,'Đã hủy',o.cancel.reason);releaseOrderStock(o);if(o.paid)o.refund=true;save();render();toast('Đã hủy đơn và giải phóng hàng.');});break;}
 case 'reject-cancel':reasonForm('Từ chối yêu cầu hủy #'+id,'reject-cancel',id,'Lý do từ chối *');break;
 case 'delivery-failed':reasonForm('Ghi nhận giao hàng thất bại','delivery-failed',id);break;
 case 'incident-order':reasonForm('Ghi nhận sự cố và hủy đơn','incident-order',id,'Lý do không thể cung cấp hàng / sai thông tin *');break;
 case 'return-order':{let o=getOrder(id);if(o?.status!=='Giao thất bại')return;confirmAction('Xác nhận đã nhận hàng hoàn?','Tồn khả dụng sẽ được cộng lại khi hàng hoàn thực tế đã được kiểm tra.',()=>{releaseOrderStock(o);setOrderState(o,'Đã hủy','Đã kiểm tra và nhận hàng hoàn thực tế');if(o.paid)o.refund=true;save();render();toast('Đã ghi nhận hàng hoàn.');});break;}
 case 'product-form':openProduct(id);break;
 case 'delete-product':{let p=product(id);confirmAction('Xóa sản phẩm?','Sản phẩm sẽ được ẩn khỏi cửa hàng; lịch sử đơn mua vẫn giữ thông tin thiết kế đã đặt.',()=>{p.active=false;save();render();toast('Đã ẩn sản phẩm.');});break;}
 case 'category-form':{let c=b.dataset.name||'';modal(c?'Sửa danh mục':'Thêm danh mục','<form data-form="category" data-old="'+esc(c)+'">'+input('Tên danh mục *','name',c,'text','required maxlength="60"')+errors+'<div class="actions end">'+btn('Hủy','close-modal')+'<button class="btn primary">Lưu danh mục</button></div></form>');break;}
 case 'delete-category':{let c=b.dataset.name;if(db.products.some(p=>p.category===c))return toast('Danh mục đang có sản phẩm. Hãy chuyển sản phẩm sang danh mục khác trước.','error');confirmAction('Xóa danh mục?',c,()=>{db.categories=db.categories.filter(x=>x!==c);save();render();});break;}
 case 'inventory-form':openInventory(id);break;
 case 'user-form':openUser(id);break;
 case 'toggle-user':{let u=db.users.find(u=>u.id===Number(id));if(u.id===user().id)return toast('Không thể khóa chính tài khoản đang đăng nhập.','error');confirmAction(u.status==='locked'?'Mở khóa tài khoản?':'Khóa tài khoản?',u.name,()=>{u.status=u.status==='locked'?'active':'locked';save();render();toast('Đã cập nhật trạng thái tài khoản.');});break;}
 case 'delete-user':{let u=db.users.find(u=>u.id===Number(id));if(u.id===user().id)return toast('Không thể xóa chính tài khoản đang đăng nhập.','error');confirmAction('Xóa tài khoản?',u.name+' sẽ không thể đăng nhập; dữ liệu lịch sử được giữ cho bản mẫu.',()=>{db.users=db.users.filter(x=>x.id!==u.id);save();render();toast('Đã xóa tài khoản.');});break;}
 case 'reset-user':modal('Đặt lại mật khẩu dùng thử','<form data-form="admin-password" data-id="'+id+'">'+input('Mật khẩu mới *','password','','password','required minlength="8"')+errors+'<div class="actions end">'+btn('Hủy','close-modal')+'<button class="btn primary">Lưu mật khẩu</button></div></form>');break;
 case 'promotion-form':openPromotion(id);break;
 case 'toggle-promotion':case 'end-promotion':case 'delete-promotion':{let p=db.promotions.find(p=>p.id===Number(id));confirmAction('Cập nhật chương trình?',p.name,()=>{if(action==='delete-promotion')db.promotions=db.promotions.filter(x=>x.id!==p.id);else p.status=action==='end-promotion'?'ended':p.status==='paused'?'active':'paused';save();render();toast('Đã cập nhật chương trình.');});break;}
 case 'support-detail':openTicket(id);break;
 case 'task-form':openTask(id);break;
 case 'cancel-task':confirmAction('Hủy công việc?','Công việc được lưu ở trạng thái Đã hủy.',()=>{db.tasks.find(t=>t.id===Number(id)).status='Đã hủy';save();render();toast('Đã hủy công việc.');});break;
 case 'feedback-detail':{let r=db.reviews.find(r=>r.id===Number(id));if(r)modal('Chi tiết phản hồi',reviewCard(r)+'<p>Sản phẩm: '+esc(product(r.productId)?.name||'Sản phẩm đã ẩn')+'</p><p>Đơn hàng: #'+r.orderId+'</p><div class="notice">Nội dung chỉ xem; Quản lý không sửa hoặc xóa phản hồi.</div>');break;}
 case 'feedback-ticket':openTicket(id,false,true);break;
 case 'export-report':{let type=pageState.type||'revenue',rows=type==='inventory'?[['Sản phẩm','Tồn khả dụng','Giá trị tồn'],...db.products.map(p=>[p.name,p.stock,p.stock*p.price])]:[['Mã đơn','Ngày','Trạng thái','Thanh toán','Tổng tiền'],...reportOrders().map(o=>[o.id,date(o.date),o.status,o.paid?'Đã thanh toán':'Chưa thanh toán',o.total])];exportFile('moc-bao-cao-'+type+'.csv','\uFEFF'+rows.map(r=>r.map(c=>'"'+String(c).replace(/"/g,'""')+'"').join(',')).join('\r\n'),'text/csv;charset=utf-8');toast('Đã xuất dữ liệu báo cáo.');break;}
 case 'notifications':{let links=session.role==='manager'?[['Phản hồi mới từ khách hàng','/manage/feedback/'],['Kiểm tra công việc trong ngày','/manage/tasks/']]:[[db.orders.filter(o=>o.status==='Chờ xác nhận').length+' đơn đang chờ xác nhận','/manage/orders/'],[db.tickets.filter(t=>t.status==='Chờ xử lý').length+' yêu cầu cần phản hồi','/manage/support/']];modal('Những điều cần chú ý',links.map(([l,h])=>link(l+' '+icon('arrow',16),h,'notification-link')).join(''));break;}
 }
});
document.addEventListener('change',e=>{
 let t=e.target,action=t.dataset.change;
 if(action==='sort'){let q=new URLSearchParams(location.search);q.set('sort',t.value);navigate('/products/?'+q);}
 if(action==='cart-all'){cart().forEach(i=>{let p=product(i.id);i.selected=t.checked&&p?.active&&p.stock>0;});save();render();}
 if(action==='cart-select'){cart()[Number(t.dataset.index)].selected=t.checked;save();render();}
 if(action==='saved-address'){let a=user().addresses.find(a=>a.id===Number(t.value)),f=t.closest('form');for(let key of ['name','phone','address'])f.elements[key].value=a?.[key]||'';}
 if(action==='payment-method'){let o=ownOrder(t.closest('form').dataset.id);$('#payment-method-info').innerHTML=paymentMethodInfo(t.value,o);}
});
document.addEventListener('submit',async e=>{
 let f=e.target;if(!f.matches('[data-form]'))return;e.preventDefault();if(f.dataset.busy)return;
 let type=f.dataset.form,d=Object.fromEntries(new FormData(f)),id=f.dataset.id;
 let permission={product:'product-form',category:'category-form',inventory:'inventory-form',user:'user-form','admin-password':'reset-user',promotion:'promotion-form',task:'task-form','reject-cancel':'reject-cancel','delivery-failed':'delivery-failed','incident-order':'incident-order','report-filter':'export-report'};
 if(permission[type]&&!managementCan(permission[type]))return formError(f,'Bạn không có quyền thực hiện thao tác này.');
 let oldError=$('.form-error',f);if(oldError)oldError.hidden=true;$$('[aria-invalid]',f).forEach(x=>x.removeAttribute('aria-invalid'));
 f.dataset.busy='true';
 try{
 switch(type){
 case 'search':navigate('/products/?q='+encodeURIComponent(d.q.trim()));break;
 case 'filters':{let q=new URLSearchParams();for(let [k,v] of Object.entries(d))if(v)q.set(k,v);navigate('/products/?'+q);break;}
 case 'login':{
  let key=normalize(d.identifier.trim()),attempt=db.loginAttempts[key]||{count:0,until:0};if(attempt.until>Date.now())return formError(f,'Đã sai 5 lần. Vui lòng thử lại sau '+Math.ceil((attempt.until-Date.now())/1000)+' giây.','identifier');
  if(attempt.until&&attempt.until<=Date.now())attempt={count:0,until:0};
  let u=db.users.find(u=>u.email.toLowerCase()===d.identifier.trim().toLowerCase()||u.phone===d.identifier.trim());
  if(!u||u.password!==d.password){attempt.count++;if(attempt.count>=5)attempt.until=Date.now()+60000;db.loginAttempts[key]=attempt;save();return formError(f,'Tài khoản hoặc mật khẩu không chính xác.'+(attempt.count>=5?' Tạm khóa đăng nhập 60 giây.':''),'password');}
  if(u.status!=='active')return formError(f,u.status==='pending'?'Tài khoản chưa xác thực OTP. Hãy hoàn thành đăng ký.':'Tài khoản bị khóa hoặc vô hiệu hóa. Liên hệ hỗ trợ / Admin.','identifier');
  delete db.loginAttempts[key];session={id:u.id,role:u.role};sessionStorage.setItem('moc-session',JSON.stringify(session));save();
  let next=sessionStorage.getItem('moc-next');sessionStorage.removeItem('moc-next');
  let pending=JSON.parse(sessionStorage.getItem('moc-pending-cart')||'null');sessionStorage.removeItem('moc-pending-cart');
  if(u.role==='customer'&&pending){addCart(pending.id,pending.qty,pending.size,pending.color);navigate('/cart/');}
  else navigate(u.role==='customer'?(next&&!next.startsWith('/manage')?next:'/'):u.role==='manager'?'/manage/':'/manage/orders/');
  toast('Chào '+u.name+', mừng bạn trở lại.');break;}
 case 'register':{
  if(!strongPassword(d.password))return formError(f,'Mật khẩu cần ít nhất 8 ký tự, gồm chữ hoa, chữ thường, số và ký tự đặc biệt.','password');
  if(d.password!==d.confirm)return formError(f,'Mật khẩu xác nhận chưa khớp.','confirm');
  if(db.users.some(u=>u.email.toLowerCase()===d.email.trim().toLowerCase()||u.phone===d.phone))return formError(f,'Email hoặc số điện thoại đã được sử dụng. Hãy đăng nhập hoặc dùng thông tin khác.','email');
  let u={id:uid(),name:d.name.trim(),email:d.email.trim().toLowerCase(),phone:d.phone,password:d.password,role:'customer',status:'pending',birthday:'',avatar:'',addresses:[]};if(!u.name)return formError(f,'Hãy nhập họ tên.','name');
  db.users.push(u);save();sessionStorage.setItem('moc-otp',JSON.stringify({id:u.id,expires:Date.now()+300000}));navigate('/verify/');break;}
 case 'verify':{let p=JSON.parse(sessionStorage.getItem('moc-otp')||'null');if(!p)return formError(f,'Không có đăng ký chờ xác nhận. Hãy quay lại đăng ký.');if(p.expires<Date.now())return formError(f,'Mã OTP hết hạn. Hãy gửi lại mã.','otp');if(d.otp!=='123456')return formError(f,'Mã OTP không đúng.','otp');let u=db.users.find(u=>u.id===p.id);if(!u||u.status!=='pending')return formError(f,'Đăng ký không còn khả dụng.');u.status='active';save();sessionStorage.removeItem('moc-otp');navigate('/login/');toast('Đăng ký thành công. Bạn có thể đăng nhập.');break;}
 case 'forgot':{let u=db.users.find(u=>u.email.toLowerCase()===d.email.trim().toLowerCase()&&u.status==='active');sessionStorage.setItem('moc-reset',JSON.stringify({id:u?.id||null,expires:Date.now()+300000}));navigate('/reset-password/');toast('Nếu email đang hoạt động, bạn có thể tiếp tục với OTP mô phỏng.');break;}
 case 'reset-password':{let p=JSON.parse(sessionStorage.getItem('moc-reset')||'null');if(!p||p.expires<Date.now()||d.otp!=='123456')return formError(f,'OTP không hợp lệ hoặc hết hạn.','otp');let u=db.users.find(u=>u.id===p.id&&u.status==='active');if(!u)return formError(f,'Không có tài khoản hoạt động phù hợp. Kiểm tra email đã đăng ký.');if(!strongPassword(d.password))return formError(f,'Mật khẩu chưa đủ mạnh (hoa, thường, số, ký tự đặc biệt; từ 8 ký tự).','password');if(d.password!==d.confirm)return formError(f,'Mật khẩu xác nhận không khớp.','confirm');u.password=d.password;save();sessionStorage.removeItem('moc-reset');navigate('/login/');toast('Đã đặt lại mật khẩu.');break;}
 case 'add-cart':{let qty=Number(d.qty);if(!Number.isInteger(qty)||qty<1)return formError(f,'Số lượng phải là số nguyên dương.','qty');addCart(Number(id),qty,d.size,d.color);break;}
 case 'contact':{if(!validContact(d.contact.trim()))return formError(f,'Hãy nhập email hoặc số điện thoại hợp lệ.','contact');if(!d.name.trim()||d.content.trim().length<10)return formError(f,'Hãy nhập họ tên và lời nhắn từ 10 ký tự.');let last=Number(sessionStorage.getItem('moc-last-contact')||0);if(Date.now()-last<30000)return formError(f,'Bạn vừa gửi yêu cầu. Hãy chờ 30 giây trước khi gửi tiếp.');let t={id:'HT'+Date.now().toString().slice(-7),userId:user()?.id||null,name:d.name.trim(),contact:d.contact.trim(),subject:d.subject,content:d.content.trim(),status:'Chờ xử lý',date:now(),messages:[]};db.tickets.unshift(t);save();sessionStorage.setItem('moc-last-contact',Date.now());f.reset();modal('MỘC đã nhận lời nhắn của bạn.','<div class="success-mark">'+icon('check',30)+'</div><p>Mã yêu cầu: <b>#'+t.id+'</b></p><p>Trạng thái: Chờ xử lý. Chúng mình dự kiến phản hồi trong vòng 24 giờ làm việc.</p>'+(user()?link('Theo dõi yêu cầu','/account/support/','btn primary'):link('Tiếp tục khám phá','/products/','btn primary')));break;}
 case 'checkout':{
  let items=selectedItems();if(!items.length)return formError(f,'Hãy chọn ít nhất một sản phẩm.');if(!d.name.trim()||!/^0\d{9}$/.test(d.phone)||d.address.trim().length<10)return formError(f,'Thông tin giao nhận thiếu hoặc không đúng định dạng.');
  let quantities={};for(let i of items){quantities[i.id]=(quantities[i.id]||0)+i.qty;let p=i.p;if(!p?.active||quantities[i.id]>p.stock)return formError(f,'Sản phẩm '+(p?.name||'đã ngừng bán')+' không đủ hàng. Hãy điều chỉnh giỏ hàng.');}
  let changed=items.some(i=>i.price!==i.p.price);if(changed){cart().forEach(i=>{if(product(i.id))i.price=product(i.id).price;});save();return formError(f,'Giá đã thay đổi. Vui lòng tải lại và xác nhận tổng tiền mới.');}
  let applied=d.coupon.trim()?discountFor(d.coupon.trim(),items):{amount:0};if(applied.error)return formError(f,applied.error,'coupon');
  if(Math.round(applied.amount)!==Math.round(pageState.discount||0)){pageState.checkout=d;pageState.coupon=d.coupon.trim();pageState.discount=applied.amount;render();return toast('Đã cập nhật ưu đãi. Kiểm tra tổng tiền và xác nhận lại.','error');}
  let sum=subtotal(items),shipping=sum>=799000?0:30000,o={id:'MOC'+Date.now().toString().slice(-7),userId:user().id,date:now(),name:d.name.trim(),phone:d.phone,address:d.address.trim(),note:d.note.trim(),payment:d.payment,paid:false,shipping,discount:applied.amount||0,coupon:applied.promo?.code||'',status:d.payment==='COD'?'Chờ xác nhận':'Chờ thanh toán',items:items.map(i=>({id:i.id,name:i.p.name,image:i.p.image,price:i.p.price,qty:i.qty,size:i.size,color:i.color})),transaction:null,history:[]};
  o.total=sum+shipping-o.discount;o.history.push({status:o.status,date:now()});if(d.payment!=='COD')o.expiresAt=Date.now()+30*60000;
  items.forEach(i=>i.p.stock-=i.qty);if(applied.promo)applied.promo.used++;db.orders.unshift(o);db.carts[user().id]=cart().filter(i=>!i.selected);save();pageState={};navigate(d.payment==='COD'?'/order-success/'+o.id+'/':'/payment/'+o.id+'/');break;}
 case 'payment':{
  let o=ownOrder(id);if(!o||o.status!=='Chờ thanh toán'||o.paid)return formError(f,'Đơn không đủ điều kiện thanh toán.');
  if(o.expiresAt&&o.expiresAt<Date.now()&&o.transaction?.status!=='Đang đối soát'){setOrderState(o,'Đã hủy','Hết thời hạn giữ hàng, chưa phát sinh giao dịch đang đối soát');releaseOrderStock(o);save();navigate('/account/orders/'+o.id+'/');toast('Đơn đã hết hạn giữ hàng.','error');return;}
  let transaction=o.transaction?.status==='Đang đối soát'?o.transaction:{id:'GD'+uid(),date:now(),amount:o.total,method:d.method||o.payment};o.payment=transaction.method||o.payment;
  if(d.result==='success'){transaction.status='Đã thanh toán';o.paid=true;o.transaction=transaction;setOrderState(o,'Chờ xác nhận','Giao dịch '+transaction.id+' đã được xác minh (mô phỏng)');save();navigate('/order-success/'+id+'/');toast('Thanh toán mô phỏng thành công.');}
  else {transaction.status=['pending','mismatch'].includes(d.result)?'Đang đối soát':d.result==='expired'?'Hết hạn giao dịch':'Thất bại';o.transaction=transaction;(o.transactions||(o.transactions=[])).push({...transaction});o.history.push({status:'Thanh toán: '+transaction.status,date:now()});save();render();toast(transaction.status==='Đang đối soát'?'Đang đối soát. Chỉ tra cứu giao dịch hiện có, không khởi tạo thu tiền mới.':'Chưa thanh toán thành công. Có thể thử lại.', 'error');}break;}
 case 'order-search':pageState.orderQuery=d.q.trim();render();break;
 case 'profile':{
  let u=user();if(!u||!d.name.trim())return formError(f,'Họ tên không được để trống.','name');if(db.users.some(x=>x.id!==u.id&&(x.email.toLowerCase()===d.email.toLowerCase()||x.phone===d.phone)))return formError(f,'Email hoặc số điện thoại đã thuộc tài khoản khác.');
  let image=await readImage(d.avatar);Object.assign(u,{name:d.name.trim(),email:d.email.trim().toLowerCase(),phone:d.phone,birthday:d.birthday,avatar:image||u.avatar});save();render();toast('Đã lưu thông tin cá nhân.');break;}
 case 'address':{let u=user(),old=u.addresses.find(a=>a.id===Number(id)),a={id:old?.id||uid(),name:d.name.trim(),phone:d.phone,address:d.address.trim(),default:!!d.default};if(!a.name||a.address.length<10||!/^0\d{9}$/.test(a.phone))return formError(f,'Hãy kiểm tra họ tên, số điện thoại và địa chỉ.');if(a.default)u.addresses.forEach(x=>x.default=false);if(old)Object.assign(old,a);else u.addresses.push(a);if(!u.addresses.some(x=>x.default))u.addresses[0].default=true;save();closeModal();render();toast('Đã lưu địa chỉ.');break;}
 case 'change-password':{let u=user();if(u.password!==d.current)return formError(f,'Mật khẩu hiện tại không đúng.','current');if(!strongPassword(d.password))return formError(f,'Mật khẩu mới chưa đủ mạnh.','password');if(d.password!==d.confirm)return formError(f,'Mật khẩu xác nhận không khớp.','confirm');u.password=d.password;save();f.reset();toast('Đã đổi mật khẩu.');break;}
 case 'cancel-request':{let o=ownOrder(id);if(!o||!['Chờ thanh toán','Chờ xác nhận','Đang xử lý'].includes(o.status)||o.cancel?.status==='Chờ xử lý')return formError(f,'Đơn không đủ điều kiện yêu cầu hủy.');if(d.reason.trim().length<5)return formError(f,'Hãy cho MỘC biết lý do hủy.','reason');o.cancel={status:'Chờ xử lý',reason:d.reason.trim(),date:now()};o.history.push({status:'Yêu cầu hủy đang chờ xử lý',date:now()});save();closeModal();render();toast('Đã gửi yêu cầu. Đơn chờ nhân viên duyệt, chưa bị hủy.');break;}
 case 'review':{
  let o=ownOrder(f.dataset.order),pid=Number(f.dataset.product),r=db.reviews.find(r=>r.id===Number(id));
  if(!o||o.status!=='Hoàn thành'||!o.items.some(i=>i.id===pid)||r&&r.userId!==user().id)return formError(f,'Bạn không có quyền đánh giá sản phẩm này.');
  if(r&&Date.now()-new Date(r.date)>30*864e5)return formError(f,'Đã hết thời hạn chỉnh sửa 30 ngày.');
  let stars=Number(d.stars),content=d.content.trim();if(![1,2,3,4,5].includes(stars)||content.length<10||content.length>1000)return formError(f,'Chọn số sao và nhập nhận xét từ 10 đến 1.000 ký tự.');
  if(/\b(spam|fuck|shit)\b/i.test(content))return formError(f,'Nội dung có từ ngữ không phù hợp. Hãy chỉnh sửa.','content');
  let image=await readImage(d.image);let value={stars,content,image:image||(d.removeImage?'':r?.image||'')};if(r)Object.assign(r,value);else{if(db.reviews.some(x=>x.orderId===o.id&&x.productId===pid&&x.userId===user().id))return formError(f,'Bạn đã đánh giá sản phẩm trong đơn này.');db.reviews.push({id:uid(),userId:user().id,orderId:o.id,productId:pid,name:user().name,date:now(),...value});}save();closeModal();render();toast('Cảm ơn bạn đã chia sẻ cùng MỘC.');break;}
 case 'manage-filter':Object.assign(pageState,d);render();break;
 case 'reject-cancel':{let o=getOrder(id);if(o?.cancel?.status!=='Chờ xử lý')return formError(f,'Không có yêu cầu hủy đang chờ.');if(d.reason.trim().length<5)return formError(f,'Hãy nhập lý do.');o.cancel.status='Đã từ chối';o.cancel.reply=d.reason.trim();o.history.push({status:'Từ chối yêu cầu hủy',date:now(),note:d.reason.trim()});save();closeModal();render();toast('Đã phản hồi yêu cầu hủy.');break;}
 case 'delivery-failed':case 'incident-order':{
  let o=getOrder(id);if(!o||(type==='delivery-failed'?o.status!=='Đang giao':!['Chờ xác nhận','Đang xử lý'].includes(o.status)))return formError(f,'Trạng thái đơn không phù hợp.');
  if(d.reason.trim().length<5)return formError(f,'Hãy nhập lý do cụ thể.');
  if(type==='delivery-failed')setOrderState(o,'Giao thất bại',d.reason.trim());else {setOrderState(o,'Đã hủy','Sự cố: '+d.reason.trim());releaseOrderStock(o);if(o.paid)o.refund=true;}
  save();closeModal();render();toast('Đã ghi nhận sự cố.');break;}
 case 'product':{
  let p=product(id),price=Number(d.price),stock=Number(d.stock),old=Number(d.old);
  if(!d.name.trim()||!db.categories.includes(d.category)||!Number.isInteger(price)||price<=0||!Number.isInteger(stock)||stock<0||old<0)return formError(f,'Tên, danh mục, giá và tồn kho cần hợp lệ.');
  if(old&&old<price)return formError(f,'Giá gốc phải bằng hoặc lớn hơn giá bán.','old');
  let colors=d.colors.split(',').map(x=>x.trim()).filter(Boolean),sizes=d.sizes.split(',').map(x=>x.trim()).filter(Boolean);if(!colors.length||!sizes.length)return formError(f,'Hãy nhập màu sắc và kích thước.');
  let image=await readImage(d.image),value={name:d.name.trim(),category:d.category,brand:d.brand,price,old,stock,colors,sizes,tag:d.tag,description:d.description.trim(),active:!!d.active,image:image||p?.image||'p1.jpg'};
  if(p)Object.assign(p,value);else db.products.push({id:uid(),...value});save();closeModal();render();toast('Đã lưu sản phẩm, cửa hàng đã cập nhật.');break;}
 case 'category':{let name=d.name.trim(),old=f.dataset.old;if(!name)return formError(f,'Hãy nhập tên danh mục.');if(db.categories.some(c=>normalize(c)===normalize(name)&&c!==old))return formError(f,'Tên danh mục đã tồn tại.');if(old){db.categories=db.categories.map(c=>c===old?name:c);db.products.forEach(p=>{if(p.category===old)p.category=name;});}else db.categories.push(name);save();closeModal();render();toast('Đã lưu danh mục.');break;}
 case 'inventory':{
  let p=product(id),n=Number(d.quantity);if(!Number.isInteger(n)||n<0||d.type!=='Điều chỉnh sau kiểm kê'&&n===0)return formError(f,'Số lượng phải là số nguyên hợp lệ.','quantity');
  let delta=d.type==='Nhập kho'?n:d.type==='Xuất kho'?-n:n-p.stock;if(p.stock+delta<0)return formError(f,'Số xuất vượt tồn khả dụng ('+p.stock+').','quantity');if(d.note.trim().length<5)return formError(f,'Hãy ghi lý do thay đổi.','note');
  p.stock+=delta;db.inventoryLogs.push({id:uid(),product:p.name,type:d.type,delta,author:user().name,note:d.note.trim(),date:now()});save();closeModal();render();toast(p.stock<=5?'Đã cập nhật. Cảnh báo: tồn kho từ 5 sản phẩm trở xuống.':'Đã cập nhật tồn kho.');break;}
 case 'user':{
  let u=db.users.find(u=>u.id===Number(id));if(!d.name.trim()||!/^0\d{9}$/.test(d.phone)||!ROLE_NAMES[d.role])return formError(f,'Hãy kiểm tra thông tin tài khoản.');
  if(u?.id===user().id&&d.status!=='active')return formError(f,'Không thể khóa chính tài khoản đang đăng nhập.','status');
  if(db.users.some(x=>x.id!==u?.id&&(x.email.toLowerCase()===d.email.trim().toLowerCase()||x.phone===d.phone)))return formError(f,'Email hoặc số điện thoại đã tồn tại.','email');
  if(!u&&!strongPassword(d.password))return formError(f,'Mật khẩu cần đủ hoa, thường, số, ký tự đặc biệt và từ 8 ký tự.','password');
  let value={name:d.name.trim(),email:d.email.trim().toLowerCase(),phone:d.phone,role:d.role,status:d.status};
  if(u)Object.assign(u,value);else db.users.push({id:uid(),...value,password:d.password,addresses:[],birthday:'',avatar:''});save();closeModal();render();toast('Đã lưu. Quyền mới có hiệu lực ở lần đăng nhập kế tiếp.');break;}
 case 'admin-password':{if(!strongPassword(d.password))return formError(f,'Mật khẩu chưa đủ mạnh.','password');let u=db.users.find(u=>u.id===Number(id));u.password=d.password;save();closeModal();toast('Đã đặt lại mật khẩu minh họa.');break;}
 case 'promotion':{
  let p=db.promotions.find(p=>p.id===Number(id)),value=Number(d.value),quantity=Number(d.quantity),min=Number(d.min),cap=Number(d.cap),code=d.code.trim().toUpperCase();
  if(!d.name.trim()||d.start>d.end||value<=0||d.type==='percent'&&value>100||!Number.isInteger(quantity)||quantity<(p?.used||0)||quantity<1||min<0||cap<=0)return formError(f,'Kiểm tra thời gian, mức giảm (1–100%), giới hạn giảm và lượt sử dụng.');
  if(d.type==='amount'&&value>min)return formError(f,'Mức giảm cố định không được vượt giá trị hàng đủ điều kiện tối thiểu.','min');
  if(db.promotions.some(x=>x.id!==p?.id&&x.code===code))return formError(f,'Mã ưu đãi đã tồn tại.','code');
  if(d.product!=='all'&&db.promotions.some(x=>x.id!==p?.id&&String(x.product)===d.product&&x.status==='active'&&d.status==='active'&&d.start<=x.end&&d.end>=x.start))return formError(f,'Sản phẩm đã thuộc ưu đãi khác trong cùng thời gian.','product');
  let data={name:d.name.trim(),code,type:d.type,value,quantity,min,cap,start:d.start,end:d.end,status:d.status,product:d.product};
  let commit=()=>{if(p)Object.assign(p,data);else db.promotions.push({id:uid(),used:0,...data});save();closeModal();render();toast('Đã lưu chương trình.');};
  if(p&&promoState(p)==='Đang diễn ra')confirmAction('Sửa chương trình đang diễn ra?','Thay đổi sẽ áp dụng cho những đơn hàng mới.',commit);else commit();break;}
 case 'ticket-reply':{
  let t=db.tickets.find(t=>t.id===id),customer=f.dataset.customer==='true';if(!t||(customer?t.userId!==user()?.id:!managementCan('support-detail')))return formError(f,'Không có quyền phản hồi yêu cầu.');
  if(d.content.trim().length<5)return formError(f,'Nội dung phản hồi cần từ 5 ký tự.','content');t.messages.push({author:user().name,content:d.content.trim(),date:now(),customer});t.status=customer?'Đang xử lý':d.status;save();closeModal();render();toast('Đã lưu phản hồi trong bản mẫu.');break;}
 case 'report-filter':if(d.start>d.end)return formError(f,'Ngày bắt đầu không được sau ngày kết thúc.','start');Object.assign(pageState,d);render();break;
 case 'task':{
  let t=db.tasks.find(t=>t.id===Number(id)),assignee=db.users.find(u=>u.id===Number(d.assignee)&&u.status==='active'&&['staff','admin'].includes(u.role));
  if(!d.name.trim()||!d.content.trim()||!assignee||!d.due)return formError(f,'Nhập đầy đủ thông tin và chọn nhân viên đang hoạt động.');
  if(d.due<today()&&(!t||t.due!==d.due))return formError(f,'Thời hạn mới không được trước hôm nay.','due');
  let value={name:d.name.trim(),content:d.content.trim(),assignee:assignee.id,due:d.due,priority:d.priority,status:t?d.status:'Chưa thực hiện'};if(t)Object.assign(t,value);else db.tasks.push({id:uid(),creator:user().id,...value});save();closeModal();render();toast('Đã lưu công việc.');break;}
 }
 }catch(error){formError(f,error.message||'Chưa thể lưu. Vui lòng thử lại.');}finally{delete f.dataset.busy;}
});
document.addEventListener('DOMContentLoaded',()=>{
 render();
 let role=new URLSearchParams(location.search).get('role');
 if(location.pathname==='/login/'&&ROLE_NAMES[role])$('[data-action="fill-login"][data-role="'+role+'"]')?.click();
});
