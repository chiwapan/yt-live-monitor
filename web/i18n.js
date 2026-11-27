(function (root) {
  const translations = {
    th: {
      tabOverview: 'ภาพรวม', tabCompare: 'เปรียบเทียบรายการข่าว', selectChannel: 'ช่อง…',
      datePrevious: 'วันก่อนหน้า', dateNext: 'วันถัดไป', loading: 'กำลังโหลด...',
      loadingData: 'กำลังโหลดข้อมูล...', footer: 'ข้อมูลจาก YouTube Data API · สำรวจทุก 5 นาที · เวลาไทย (ICT)',
      switchLanguage: 'Switch to English', allDates: 'ทั้งหมด', updated: 'อัปเดต',
      concurrentNowAll: 'Concurrent ตอนนี้ (รวมทุกช่อง)', liveStreamsCount: '{count} รายการ LIVE · รวม {channels} ช่อง',
      peakToday: 'Peak วันนี้ · {date}', concurrentNow: 'Concurrent ตอนนี้',
      peakViewers: 'ผู้ชมสูงสุด', concurrentViewers: 'ผู้ชมพร้อมกัน', offAir: 'ปิดรายการ',
      tableProgramLive: 'รายการ (Live)', channel: 'ช่อง', currentViewers: 'ผู้ชมตอนนี้', peak: 'Peak',
      noLiveNow: 'ไม่มีรายการ live ในขณะนี้', totalConcurrent: 'Concurrent Viewers รวมทุกช่อง',
      dateHover: 'ข้อมูลวันที่ {date} · hover ดูค่า', channels: 'ช่อง',
      backOverview: '← กลับภาพรวม', liveNow: 'กำลัง Live', onAir: 'ออกอากาศอยู่', noLive: 'ไม่มีรายการ live',
      streamCount: 'จำนวนรายการ', dateLabel: 'วันที่ {date}',
      fullDayConcurrent: 'Concurrent Viewers ทั้งวัน — {channel}',
      lineLegend: 'เส้นทึบ = LIVE · เส้นประ = จบแล้ว · hover ดูค่า',
      streamList: 'รายการ', start: 'เริ่ม', endLatest: 'จบ / ล่าสุด', status: 'สถานะ',
      peakAt: 'Peak เมื่อ', now: 'ตอนนี้', liveStatus: 'LIVE', endedStatus: 'จบแล้ว',
      streamCharts: 'กราฟแยกรายการ', showAllCharts: 'แสดงกราฟทั้งหมด {count} รายการ ↓',
      people: 'คน', compareLoadError: 'โหลดข้อมูลเปรียบเทียบไม่สำเร็จ',
      compareLiveNews: 'เปรียบเทียบ Live รายการข่าว',
      chooseRange: 'เลือกช่วงเวลาที่ต้องการดู (การ์ดด้านล่าง) · Peak viewers รายวัน',
      days: '{count} วัน', noData: 'ยังไม่มีข้อมูล', latest: 'ล่าสุด',
      chooseDayChart: 'เลือกวัน เพื่อดูกราฟ concurrent รายวันของแต่ละรายการ (ใครขึ้นตรงไหน)',
      chooseDay: '-- เลือกวัน --',
      dailyConcurrent: 'Concurrent รายวัน — {slot} · {date}',
      dailyChartHint: 'ทุกเส้นใช้เวลาเดียวกัน · ค่าระหว่างจุดวัดคำนวณคั่น',
      peakTrend: 'แนวโน้ม Peak — {slot}',
      peakCompareHint: 'Peak viewers · Δ% เทียบวันก่อนหน้า · เวลาออกอากาศ',
      date: 'วันที่', noProgramDataToday: 'ไม่มีข้อมูลรายการในวันนี้',
      noDataSelectedDate: 'ยังไม่มีข้อมูลในวันที่เลือก',
      loadCompareFailed: 'โหลดข้อมูลเปรียบเทียบไม่สำเร็จ', loadFailed: 'โหลดข้อมูลไม่สำเร็จ: {error}',
    },
    en: {
      tabOverview: 'Overview', tabCompare: 'Compare News Programs', selectChannel: 'Channel…',
      datePrevious: 'Previous day', dateNext: 'Next day', loading: 'Loading...',
      loadingData: 'Loading data...', footer: 'YouTube Data API · Polled every 5 minutes · Thailand time (ICT)',
      switchLanguage: 'เปลี่ยนเป็นภาษาไทย', allDates: 'All dates', updated: 'Updated',
      concurrentNowAll: 'Current concurrent viewers (all channels)', liveStreamsCount: '{count} live streams · {channels} channels',
      peakToday: "Today's peak · {date}", concurrentNow: 'Current concurrent viewers',
      peakViewers: 'Peak viewers', concurrentViewers: 'Concurrent viewers', offAir: 'Off air',
      tableProgramLive: 'Program (Live)', channel: 'Channel', currentViewers: 'Current viewers', peak: 'Peak',
      noLiveNow: 'No programs are live right now', totalConcurrent: 'Total concurrent viewers (all channels)',
      dateHover: 'Data for {date} · hover for details', channels: 'Channels',
      backOverview: '← Back to overview', liveNow: 'Live now', onAir: 'On air', noLive: 'No live programs',
      streamCount: 'Programs', dateLabel: 'Date: {date}',
      fullDayConcurrent: 'Concurrent viewers for the day — {channel}',
      lineLegend: 'Solid line = live · Dashed line = ended · hover for details',
      streamList: 'Programs', start: 'Started', endLatest: 'Ended / Latest', status: 'Status',
      peakAt: 'Peak time', now: 'Now', liveStatus: 'LIVE', endedStatus: 'Ended',
      streamCharts: 'Program charts', showAllCharts: 'Show all {count} program charts ↓',
      people: 'viewers', compareLoadError: 'Could not load comparison data',
      compareLiveNews: 'Live news program comparison',
      chooseRange: 'Choose a time range · Daily peak viewers',
      days: '{count} days', noData: 'No data yet', latest: 'Latest',
      chooseDayChart: 'Choose a day to compare each program’s concurrent viewers',
      chooseDay: '-- Select a day --',
      dailyConcurrent: 'Daily concurrent viewers — {slot} · {date}',
      dailyChartHint: 'All series use the same timestamps · values between observations are interpolated',
      peakTrend: 'Peak trend — {slot}',
      peakCompareHint: 'Peak viewers · Δ% vs. previous day · airtime',
      date: 'Date', noProgramDataToday: 'No program data for this day',
      noDataSelectedDate: 'No data for the selected date',
      loadCompareFailed: 'Could not load comparison data', loadFailed: 'Could not load data: {error}',
    },
  };

  const EN_CHANNEL_HANDLES = {
    'ThaiRath News': '@thairathnews',
    'ThaiRath Variety': '@thairathvariety',
    'ข่าวช่อง8': '@thaich8news',
    'Amarin TV': '@amarintvhd',
    'โหนกระแส': '@honekrasaeofficial',
    'เรื่องเล่าเช้านี้': '@morningnewstv3',
    'ครอบครัวข่าว3': '@krobkruakao3',
    'สรยุทธ กรรมกรข่าว': '@sorrayuth9115',
    'ข่าวเวิร์คพอยท์ 23': '@workpointnews23',
    'Dailynews Online': '@dailynewsonlineofficial',
    'Ch7HD': '@ch7hd',
    'Ch7HDNews': '@ch7hdnews',
    'TERO ENTERTAINMENT': '@tero_entertainment',
    'Phutta Talk': '@phuttatalk',
    'sondhitalk': '@sondhitalk',
    'Thai PBS': '@thaipbs',
    'THE STANDARD': '@thestandardnews',
    'ช่อง8 Thai Ch8': '@thaich8',
    'PPTV HD 36': '@pptvhd36',
    'terodigital': '@tero_digital',
    'ข่าวช่องวัน': '@onenews31',
    'TODAY': '@todayth',
    'matichon tv': '@matichontv',
    'TOP NEWS LIVE': '@topnewslive77',
    'Thairath Sport': '@thairathsport',
    'News1': '@news1vdo',
    'Jomquan': '@jomquan',
    'แนวหน้าออนไลน์': '@naewnaonline',
    'suthichai live': '@suthichailive',
    'NationTV Live': '@nationtv22live',
    'TNN': '@tnn.online',
    'SiroteTalk': '@sirotetalk',
    'อาร์ท เอกรัฐ': '@อารทเอกรฐ',
    'ThaiPBSNews': '@thaipbsnews',
    'Ejan : อีจัน': '@ejan',
  };

  const storage = root.localStorage || { getItem: function () { return null; }, setItem: function () {} };
  const storedLanguage = storage.getItem('yt-live-monitor-language');
  let language = storedLanguage === 'en' ? 'en' : 'th';

  function t(key, values) {
    const template = (translations[language] && translations[language][key]) || translations.th[key] || key;
    return template.replace(/\{(\w+)\}/g, function (_, name) {
      return values && values[name] !== undefined ? String(values[name]) : '';
    });
  }

  function channelLabel(name) {
    return language === 'en' ? (EN_CHANNEL_HANDLES[name] || name) : name;
  }

  function setLanguage(next) {
    if (next !== 'th' && next !== 'en') return language;
    language = next;
    storage.setItem('yt-live-monitor-language', language);
    if (root.document && root.document.documentElement) root.document.documentElement.lang = language;
    return language;
  }

  const api = {
    t: t,
    channelLabel: channelLabel,
    getLanguage: function () { return language; },
    setLanguage: setLanguage,
    toggleLanguage: function () { return setLanguage(language === 'th' ? 'en' : 'th'); },
    locale: function () { return language === 'th' ? 'th-TH' : 'en-GB'; },
  };

  root.LiveMonitorI18n = api;
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
})(typeof window !== 'undefined' ? window : globalThis);
