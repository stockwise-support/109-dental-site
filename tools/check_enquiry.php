<?php
declare(strict_types=1);
define('ENQUIRY_LIBRARY_ONLY', true);
require dirname(__DIR__) . '/api/enquiry.php';
function check(bool $ok, string $message): void { if (!$ok) throw new RuntimeException($message); }
$valid = ['name'=>'Synthetic test','phone'=>'780-999-0693','email'=>'test@example.com','reason'=>'office','comments'=>'TEST ONLY','website'=>'','csrf'=>str_repeat('a',64),'request_id'=>str_repeat('b',64)];
check(enquiry_validate($valid)['name'] === $valid['name'], 'Valid enquiry rejected');
check(enquiry_validate($valid)['dentist'] === '', 'Legacy request without a preference');
$choices = [''=>'No preference', 'dr-kareem'=>'Dr. Kareem Sewidan', 'dr-steve-barkwell'=>'Dr. Steve Barkwell', 'dr-guy-girtel'=>'Dr. Guy Girtel'];
foreach ($choices as $key=>$name) {
    $request = enquiry_validate(array_replace($valid, ['reason'=>'appointment', 'dentist'=>$key]));
    $message = enquiry_message($request);
    check(str_contains($message, "Request: Request an appointment\nPreferred dentist: $name\n"), 'Wrong preference in reception email');
    check(str_contains($message, "Comments:\nTEST ONLY\n"), 'Comments changed');
}
foreach (['unknown', "dr-kareem\r\nBcc: recipient@example.com", [], null] as $unsupported) {
    try { enquiry_validate($valid + ['dentist'=>$unsupported]); throw new RuntimeException('Invalid dentist accepted'); }
    catch (InvalidArgumentException $expected) {}
}
foreach ([['name',''],['email',"test@example.com\r\nBcc: wrong@example.com"],['name',"Name\r\nInjected"],['phone','abc'],['email','invalid'],['reason','invalid'],['comments',str_repeat('a',2001)],['website','bot'],['email',[]]] as [$key,$value]) {
    $input=$valid; $input[$key]=$value; $rejected=false;
    try { enquiry_validate($input); } catch (InvalidArgumentException $e) { $rejected=true; }
    check($rejected, 'Unsafe field accepted: '.$key);
}
$dir = sys_get_temp_dir().'/109-enquiry-test-'.bin2hex(random_bytes(6));
$sends=0;
$sender=function($fields) use (&$sends) { $sends++; return true; };
try {
    check(enquiry_process($valid,'192.0.2.1',$dir,$sender,100000)===[200,'sent'],'Initial send');
    check(enquiry_process($valid,'192.0.2.1',$dir,$sender,100001)===[200,'already_sent'],'Request duplicate');
    $copy=$valid; $copy['request_id']=str_repeat('c',64);
    check(enquiry_process($copy,'192.0.2.2',$dir,$sender,100002)===[200,'already_sent'],'Content duplicate across sessions');
    check($sends===1,'Duplicate caused mail');
    for($i=1;$i<=4;$i++) { $copy['request_id']=hash('sha256',(string)$i); $copy['comments']='TEST '.$i; check(enquiry_process($copy,'192.0.2.1',$dir,$sender,100010+$i)[0]===200,'Allowed send'); }
    $copy['request_id']=hash('sha256','six'); $copy['comments']='Sixth';
    check(enquiry_process($copy,'192.0.2.2',$dir,$sender,100020)===[429,'limited'],'Global per-minute limit');
    check(enquiry_process($copy,'192.0.2.1',$dir,$sender,100080)===[429,'limited'],'Per-IP hourly limit');
    check(enquiry_process($copy,'192.0.2.2',$dir,fn($f)=>false,100080)===[503,'failed'],'Mail failure');
    check(enquiry_process($copy,'192.0.2.2',$dir,$sender,100081)===[409,'uncertain'],'Failed retry deduplicated');
    $raw=file_get_contents($dir.'/state.json');
    foreach (['test@example.com','TEST ONLY','192.0.2.1','780-999-0693','Synthetic test'] as $private) check(!str_contains($raw,$private),'Private data in state');
    $copy['request_id']=hash('sha256','newday'); $copy['comments']='Next day';
    check(enquiry_process($copy,'192.0.2.1',$dir,$sender,200000)[0]===200,'Expired records');
    check(count(json_decode(file_get_contents($dir.'/state.json'),true)['records'])===1,'Expired records retained');
    $different = $copy;
    $different['request_id'] = hash('sha256','with preference');
    $different['dentist'] = 'dr-steve-barkwell';
    check(enquiry_process($different,'192.0.2.1',$dir,$sender,200001)===[200,'sent'],'Changed dentist not reflected in duplicate check');
    $different['request_id'] = hash('sha256','same preference');
    check(enquiry_process($different,'192.0.2.1',$dir,$sender,200002)===[200,'already_sent'],'Identical preference duplicate');
    check(!str_contains(file_get_contents($dir.'/state.json'),'barkwell'),'Dentist stored as plain text');
} finally { if(file_exists($dir.'/state.json')) unlink($dir.'/state.json'); if(is_dir($dir)) rmdir($dir); }
echo "PASS: dentist choices and email body, validation, header injection, honeypot, duplicate suppression, rate limits, mail failures and private-state cleanup. No emails sent.\n";
