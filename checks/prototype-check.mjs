import fs from 'node:fs/promises';
import vm from 'node:vm';
import assert from 'node:assert/strict';
const dir = new URL('../static/js/', import.meta.url);
const memory=()=>{const m=new Map();return {getItem:k=>m.get(k)||null,setItem:(k,v)=>m.set(k,String(v)),removeItem:k=>m.delete(k),clear:()=>m.clear()};};
const nodes={}; const handlers={}; const timers=[];
const node=()=>({innerHTML:'',textContent:'',hidden:true,className:'',querySelector:()=>null,querySelectorAll:()=>[],focus(){},classList:{add(){},remove(){}}});
const loc={pathname:'/',search:'',hash:'',origin:'http://testserver'};
function setURL(url){const u=new URL(url,loc.origin);Object.assign(loc,{pathname:u.pathname,search:u.search,hash:u.hash});}
const document={getElementById:id=>nodes['#'+id]||(nodes['#'+id]=node()),querySelector:q=>nodes[q]||(nodes[q]=node()),querySelectorAll:()=>[],addEventListener:(k,fn)=>{(handlers[k]||(handlers[k]=[])).push(fn);},body:node(),activeElement:node()};
const context=vm.createContext({console,URL,URLSearchParams,Intl,Date,Math,JSON,Number,String,Set,Map,Array,Object,Boolean,RegExp,Promise,structuredClone,location:loc,document,localStorage:memory(),sessionStorage:memory(),history:{pushState:(a,b,u)=>setURL(u),replaceState:(a,b,u)=>setURL(u)},window:{addEventListener(){},scrollTo(){},setTimeout(){}},setTimeout:fn=>timers.push(fn),clearTimeout(){},navigator:{},FormData:class{constructor(form){return Object.entries(form.values);}}});
for(const name of ['data.js','app.js','storefront.js','management.js','interactions.js'])vm.runInContext(await fs.readFile(new URL(name,dir),'utf8'),context,{filename:name});
const run=s=>vm.runInContext(s,context);
const reports=[];
function check(label,fn){fn();reports.push(label);}
async function submit(type,values={},dataset={}){
 const error=node();let form={values,dataset:{form:type,...dataset},matches:()=>true,querySelector:()=>error,querySelectorAll:()=>[],elements:new Proxy({},{get:()=>({focus(){},setAttribute(){}})}),reset(){}};
 for(const h of handlers.submit||[])await h({target:form,preventDefault(){}});
 return error.textContent;
}
async function click(action,dataset={}){
 const b={dataset:{action,...dataset},disabled:false,closest:()=>null};
 for(const h of handlers.click||[])await h({target:{closest:s=>s==='a'?null:b},preventDefault(){}});
}
run('render()');
check('Trang chủ có thiết kế và đường dẫn',()=>assert.match(nodes['#app'].innerHTML,/Chạm nhẹ mùa thu/));
for(const path of ['/products/','/product/1/','/product/7/','/promotions/','/contact/','/login/','/register/','/verify/','/forgot-password/','/reset-password/']){setURL(path);run('render()');assert.ok(nodes['#app'].innerHTML.length>100);}
reports.push('10 trang công khai dựng thành công');
setURL('/login/');
assert.match(await submit('login',{identifier:'khach@moc.vn',password:'wrong'}),/không chính xác/);
assert.equal(await submit('login',{identifier:'khach@moc.vn',password:'Moc@12345'}),'');
check('Đăng nhập xác định vai trò Khách hàng',()=>assert.equal(run('session.role'),'customer'));
run("addCart(1,1,'M','Xanh denim')");
check('Thêm sản phẩm & số lượng',()=>assert.equal(run('cart()[0].qty'),1));
check('Tính mã hợp lệ',()=>assert.equal(run("discountFor('HELLOMOC',selectedItems()).amount"),45900));
check('Từ chối mã không tồn tại và hết hạn',()=>{assert.match(run("discountFor('SAI',selectedItems()).error"),/không tồn tại/);assert.match(run("discountFor('SUMMER20',selectedItems()).error"),/hết hạn/);});
let result=await submit('checkout',{name:'Khách thử',phone:'0901234567',address:'Địa chỉ minh họa cho kiểm tra',note:'',payment:'COD',coupon:''});
assert.equal(result,'');let codId=run('db.orders[0].id');
check('Đặt COD: Chờ xác nhận, trừ kho, xóa giỏ',()=>{assert.equal(run('db.orders[0].status'),'Chờ xác nhận');assert.equal(run('product(1).stock'),27);assert.equal(run('cart().length'),0);});
assert.equal(await submit('cancel-request',{reason:'Mình muốn đổi thiết kế khác.'},{id:codId}),'');
check('Yêu cầu hủy giữ nguyên trạng thái đơn',()=>{assert.equal(run('db.orders[0].status'),'Chờ xác nhận');assert.equal(run('db.orders[0].cancel.status'),'Chờ xử lý');});
run("session={id:2,role:'staff'}");setURL('/manage/orders/');await click('approve-cancel',{id:codId});run('window.modalConfirm()');
check('Nhân viên duyệt hủy mới giải phóng kho',()=>{assert.equal(run('db.orders[0].status'),'Đã hủy');assert.equal(run('product(1).stock'),28);});
run("session={id:1,role:'customer'}; addCart(2,1,'S','Đỏ trầm')");
await submit('checkout',{name:'Khách thử',phone:'0901234567',address:'Địa chỉ minh họa cho kiểm tra',note:'',payment:'QR ngân hàng',coupon:''});
const onlineId=run('db.orders[0].id');assert.equal(run('db.orders[0].status'),'Chờ thanh toán');
await submit('payment',{method:'QR ngân hàng',result:'pending'},{id:onlineId});
const tx=run('db.orders[0].transaction.id');
check('Đang đối soát: chưa trả tiền, chưa gửi xử lý',()=>{assert.equal(run('db.orders[0].paid'),false);assert.equal(run('db.orders[0].status'),'Chờ thanh toán');});
await submit('payment',{result:'mismatch'},{id:onlineId});
assert.equal(run('db.orders[0].transaction.id'),tx);
await submit('payment',{result:'success'},{id:onlineId});
check('Tra cứu cùng giao dịch, thành công chuyển Chờ xác nhận',()=>{assert.equal(run('db.orders[0].paid'),true);assert.equal(run('db.orders[0].status'),'Chờ xác nhận');assert.equal(run('db.orders[0].transaction.id'),tx);});
let count=run('db.orders[0].history.length');
await submit('payment',{result:'success'},{id:onlineId});
check('Thanh toán lặp bị từ chối',()=>assert.equal(run('db.orders[0].history.length'),count));
for(const path of ['/cart/','/checkout/','/account/','/account/addresses/','/account/security/','/account/support/','/account/orders/','/account/orders/MOC1023/','/account/orders/MOC1026/','/payment/MOC1021/','/order-success/'+onlineId+'/']){setURL(path);run('pageState={};render()');assert.ok(nodes['#app'].innerHTML.length>100);}
reports.push('11 trang riêng khách hàng dựng thành công');
run("session={id:2,role:'staff'}");
check('Nhân viên không được sửa sản phẩm hoặc xem báo cáo',()=>{assert.equal(run("managementCan('product-form')"),false);assert.equal(run("managementCan('export-report')"),false);assert.equal(run("managementCan('inventory-form')"),true);});
for(const [id,role,routes] of [[2,'staff',['dashboard','orders','inventory','support']],[4,'admin',['dashboard','products','categories','accounts','promotions','inventory','orders','support']],[3,'manager',['dashboard','reports','tasks','feedback']]]){
 run("session={id:"+id+",role:'"+role+"'}");
 for(const route of routes){setURL(route==='dashboard'?'/manage/':'/manage/'+route+'/');run('pageState={};render()');assert.ok(nodes['#app'].innerHTML.length>100);}
}
reports.push('16 màn hình quản lý theo vai trò dựng thành công');
run("session={id:2,role:'staff'}");let before=run('product(1).stock');
assert.match(await submit('inventory',{type:'Xuất kho',quantity:before+1,note:'Kiểm thử xuất quá tồn'},{id:'1'}),/vượt tồn/);
assert.equal(run('product(1).stock'),before);
await submit('inventory',{type:'Điều chỉnh sau kiểm kê',quantity:0,note:'Kiểm kê minh họa hết hàng'},{id:'1'});
check('Kho không âm; hết hàng vô hiệu hóa nút mua',()=>{assert.equal(run('product(1).stock'),0);assert.match(run('productPage(1)'),/disabled/);});
run("session={id:4,role:'admin'}");
assert.match(await submit('user',{name:'Admin',email:'admin@moc.vn',phone:'0901234570',role:'admin',status:'locked'},{id:'4'}),/chính tài khoản/);
reports.push('Admin không được tự khóa tài khoản');
run("session=null");
await submit('register',{name:'Người thử',email:'demo.test@example.com',phone:'0900000000',password:'Moc@12345',confirm:'Moc@12345'});
assert.equal(run('db.users.at(-1).status'),'pending');
assert.match(await submit('verify',{otp:'000000'}),/không đúng/);
await submit('verify',{otp:'123456'});
check('Đăng ký cần OTP đúng mới kích hoạt',()=>assert.equal(run('db.users.at(-1).status'),'active'));
console.log(JSON.stringify({passed:reports.length,checks:reports},null,2));
export default reports;
