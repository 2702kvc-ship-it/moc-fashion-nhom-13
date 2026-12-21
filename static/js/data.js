/* Dữ liệu minh họa, không kết nối cơ sở dữ liệu. */
const SEED = {
  version: 2,
  categories: ['Áo sơ mi', 'Áo thun', 'Quần', 'Váy & Đầm', 'Áo khoác', 'Phụ kiện'],
  products: [
    {id:1,name:'Áo sơ mi denim dáng rộng',category:'Áo sơ mi',price:459000,old:590000,stock:28,image:'p1.jpg',brand:'MỘC Studio',tag:'BÁN CHẠY',colors:['Xanh denim','Xanh nhạt'],sizes:['S','M','L'],description:'Chất denim cotton mềm thoáng, phom rộng nhẹ và đường may tinh tế. Một chiếc sơ mi dễ mặc từ những ngày làm việc đến cuối tuần thảnh thơi.',active:true},
    {id:2,name:'Đầm maxi dự tiệc',category:'Váy & Đầm',price:689000,old:850000,stock:16,image:'p2.jpg',brand:'MỘC Studio',tag:'MỚI',colors:['Đỏ trầm','Đen'],sizes:['S','M','L'],description:'Đầm maxi sắc đỏ, phần eo vừa vặn và tà váy chuyển động tự nhiên. Dành cho những buổi hẹn và dịp đặc biệt.',active:true},
    {id:3,name:'Quần jeans straight fit',category:'Quần',price:529000,old:650000,stock:32,image:'p3.jpg',brand:'MỘC Basics',tag:'',colors:['Xanh denim','Đen'],sizes:['S','M','L','XL'],description:'Dáng straight fit gọn gàng, denim cotton bền đẹp và thoải mái. Chiếc quần cơ bản đồng hành cùng mọi bản phối.',active:true},
    {id:4,name:'Áo thun cotton cổ tròn',category:'Áo thun',price:259000,old:320000,stock:46,image:'p4.jpg',brand:'MỘC Basics',tag:'BÁN CHẠY',colors:['Trắng','Đen','Xanh olive'],sizes:['S','M','L','XL'],description:'Cotton mềm mại, thoáng khí và dễ chăm sóc. Thiết kế tối giản dành cho những điều giản dị mỗi ngày.',active:true},
    {id:5,name:'Áo khoác bomber casual',category:'Áo khoác',price:899000,old:1090000,stock:8,image:'p5.jpg',brand:'MỘC Studio',tag:'MỚI',colors:['Cam đất','Đen'],sizes:['S','M','L'],description:'Bomber cổ tròn, khóa kéo tiện dụng và lớp lót nhẹ. Gam cam đất ấm áp cho ngày thường.',active:true},
    {id:6,name:'Túi tote vải canvas',category:'Phụ kiện',price:189000,old:250000,stock:23,image:'p6.jpg',brand:'MỘC Basics',tag:'',colors:['Tự nhiên','Đen'],sizes:['Freesize'],description:'Túi canvas dày dặn, quai đeo chắc chắn và ngăn trong tiện dụng. Mang theo mọi điều bạn cần.',active:true},
    {id:7,name:'Chân váy chữ A xếp ly',category:'Váy & Đầm',price:489000,old:0,stock:0,image:'p7.jpg',brand:'MỘC Studio',tag:'',colors:['Đen','Nâu'],sizes:['S','M','L'],description:'Nếp ly nhẹ nhàng, dáng chữ A và cạp vừa vặn cho những ngày muốn thật nữ tính.',active:true},
    {id:8,name:'Áo choàng dệt kim',category:'Áo khoác',price:599000,old:750000,stock:4,image:'p8.jpg',brand:'MỘC Studio',tag:'MỚI',colors:['Kem','Nâu'],sizes:['S','M','L'],description:'Sợi dệt mềm ấm, dáng choàng thoải mái và viền tua rua tự nhiên. Dành cho những buổi sớm dịu mát.',active:true}
  ],
  users: [
    {id:1,name:'Nguyễn Minh Anh',email:'khach@moc.vn',phone:'0901234567',password:'Moc@12345',role:'customer',status:'active',birthday:'2003-05-18',avatar:'',addresses:[{id:1,name:'Nguyễn Minh Anh',phone:'0901234567',address:'12 Nguyễn Văn Bảo, Phường Hạnh Thông, TP. Hồ Chí Minh',default:true}]},
    {id:2,name:'Trần Hoài An',email:'nhanvien@moc.vn',phone:'0901234568',password:'Moc@12345',role:'staff',status:'active',addresses:[]},
    {id:3,name:'Lê Thu Hà',email:'quanly@moc.vn',phone:'0901234569',password:'Moc@12345',role:'manager',status:'active',addresses:[]},
    {id:4,name:'Quản trị MỘC',email:'admin@moc.vn',phone:'0901234570',password:'Moc@12345',role:'admin',status:'active',addresses:[]},
    {id:5,name:'Vũ Hải Yến',email:'yen@moc.vn',phone:'0901234571',password:'Moc@12345',role:'customer',status:'locked',addresses:[]}
  ],
  promotions: [
    {id:1,name:'Chào bạn mới của MỘC',code:'HELLOMOC',type:'percent',value:10,min:399000,cap:100000,quantity:100,used:12,start:'2026-01-01',end:'2027-12-31',status:'active',product:'all'},
    {id:2,name:'Một chút yêu thương',code:'MOC50K',type:'amount',value:50000,min:699000,cap:50000,quantity:200,used:34,start:'2026-01-01',end:'2027-12-31',status:'active',product:'all'},
    {id:3,name:'Ưu đãi tháng mới',code:'NOVEMBER',type:'percent',value:15,min:999000,cap:200000,quantity:50,used:0,start:'2026-11-01',end:'2026-11-30',status:'active',product:'all'},
    {id:4,name:'Mùa hè dịu êm',code:'SUMMER20',type:'percent',value:20,min:0,cap:150000,quantity:50,used:50,start:'2026-06-01',end:'2026-08-31',status:'ended',product:'all'}
  ],
  orders: [
    {id:'MOC1027',userId:1,date:'2026-10-27T09:30:00+07:00',status:'Chờ xác nhận',payment:'COD',paid:false,shipping:30000,discount:0,items:[{id:1,name:'Áo sơ mi denim dáng rộng',price:459000,qty:1,size:'M',color:'Xanh denim',image:'p1.jpg'}]},
    {id:'MOC1026',userId:1,date:'2026-10-26T10:00:00+07:00',status:'Đang giao',payment:'MoMo',paid:true,shipping:0,discount:50000,items:[{id:2,name:'Đầm maxi dự tiệc',price:689000,qty:1,size:'S',color:'Đỏ trầm',image:'p2.jpg'},{id:6,name:'Túi tote vải canvas',price:189000,qty:1,size:'Freesize',color:'Tự nhiên',image:'p6.jpg'}]},
    {id:'MOC1023',userId:1,date:'2026-10-23T13:00:00+07:00',status:'Hoàn thành',payment:'COD',paid:true,shipping:30000,discount:0,items:[{id:4,name:'Áo thun cotton cổ tròn',price:259000,qty:1,size:'M',color:'Trắng',image:'p4.jpg'}]},
    {id:'MOC1022',userId:1,date:'2026-10-22T14:00:00+07:00',status:'Giao thành công',payment:'QR ngân hàng',paid:true,shipping:30000,discount:0,items:[{id:3,name:'Quần jeans straight fit',price:529000,qty:1,size:'M',color:'Xanh denim',image:'p3.jpg'}]},
    {id:'MOC1021',userId:1,date:'2026-10-21T09:00:00+07:00',status:'Chờ thanh toán',payment:'QR ngân hàng',paid:false,shipping:30000,discount:0,items:[{id:5,name:'Áo khoác bomber casual',price:899000,qty:1,size:'M',color:'Cam đất',image:'p5.jpg'}]},
    {id:'MOC1020',userId:1,date:'2026-10-20T11:00:00+07:00',status:'Đã hủy',payment:'COD',paid:false,shipping:30000,discount:0,items:[{id:6,name:'Túi tote vải canvas',price:189000,qty:1,size:'Freesize',color:'Tự nhiên',image:'p6.jpg'}]}
  ],
  reviews:[{id:1,userId:1,orderId:'MOC1023',productId:4,name:'Nguyễn Minh Anh',stars:5,content:'Áo mềm, chất cotton thoáng và phom rất đẹp. Mình sẽ quay lại MỘC!',date:'2026-10-24T10:00:00+07:00',image:''}],
  tickets:[{id:'HT1001',userId:1,name:'Nguyễn Minh Anh',contact:'khach@moc.vn',subject:'Tư vấn kích thước',content:'Mình cao 1m62, nặng 50kg thì nên chọn sơ mi linen size nào ạ?',status:'Chờ xử lý',date:'2026-10-27T08:00:00+07:00',messages:[]}],
  tasks:[{id:1,name:'Kiểm kê bộ sưu tập Thu',content:'Đối chiếu số lượng và kiểm tra chất lượng các mẫu áo khoác.',assignee:2,due:'2026-10-30',status:'Đang thực hiện',priority:'Cao'},{id:2,name:'Chuẩn bị đơn hàng trong ngày',content:'Xác nhận và đóng gói các đơn đã đủ điều kiện xử lý.',assignee:2,due:'2026-10-28',status:'Chưa thực hiện',priority:'Bình thường'},{id:3,name:'Sắp xếp khu trưng bày',content:'Hoàn thiện khu trưng bày bộ sưu tập mới.',assignee:2,due:'2026-10-26',status:'Hoàn thành',priority:'Bình thường'}],
  inventoryLogs:[], carts:{}, loginAttempts:{}
};
SEED.orders.forEach(o=>{
  o.name='Nguyễn Minh Anh'; o.phone='0901234567'; o.address='12 Nguyễn Văn Bảo, Phường Hạnh Thông, TP. Hồ Chí Minh';
  o.total=o.items.reduce((s,i)=>s+i.price*i.qty,0)+o.shipping-o.discount;
  o.history=[{status:'Đã đặt hàng',date:o.date},{status:o.status,date:o.date}];
  o.transaction=o.paid?{id:'GD-'+o.id,status:'Đã thanh toán',date:o.date}:null;
});
const ROLE_NAMES={customer:'Khách hàng',staff:'Nhân viên',manager:'Quản lý',admin:'Admin'};
const ORDER_STATES=['Chờ thanh toán','Chờ xác nhận','Đang xử lý','Đang giao','Giao thành công','Hoàn thành','Đã hủy','Giao thất bại'];
const MANAGEMENT = [
  ['dashboard','Tổng quan','grid','', ['staff','admin','manager']],
  ['orders','Đơn hàng','bag','UC14',['staff','admin']],
  ['products','Sản phẩm','shirt','UC11',['admin']],
  ['categories','Danh mục','layers','UC11',['admin']],
  ['inventory','Tồn kho','box','UC15',['staff','admin']],
  ['accounts','Tài khoản','users','UC12',['admin']],
  ['promotions','Khuyến mãi','ticket','UC13',['admin']],
  ['support','Hỗ trợ khách hàng','chat','UC16',['staff','admin']],
  ['reports','Báo cáo thống kê','chart','UC17',['manager']],
  ['tasks','Công việc','check','UC18',['manager']],
  ['feedback','Phản hồi khách hàng','star','UC19',['manager']]
];