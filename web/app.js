/* CopyPro – UI. Every backend call goes through api() -> window.pywebview.api (see app.py). */
"use strict";

// ---------------------------------------------------------------- i18n [ar, en]
const I18N = {
  tagline: ["نظام مكتب الاستنساخ", "Copy-shop system"],
  tab_dashboard: ["لوحة التحكم", "Dashboard"], tab_files: ["الوارد", "Inbox"],
  tab_viewer: ["المستعرض", "Viewer"], tab_print: ["السجل", "Log"], tab_log: ["السجل", "Log"],
  tab_ids: ["الهويات", "ID cards"], tab_mobile: ["الموبايل", "Phone"], mm: ["ملم", "mm"],
  mob_count: ["{n} ملف من الموبايل", "{n} from phone"], mob_empty: ["ما وصل شي من الموبايل بعد. ملفات رابط الزبون واستقبال الموبايل تظهر هنا.", "Nothing from a phone yet. Customer-link and phone uploads land here."],
  mob_move_hint: ["انقر الملف ليظهر خيار النقل", "Tap a file to move it"],
  id_kind: ["نوع المستمسك", "Document type"], idk_unified: ["البطاقة الموحدة", "National ID card"], idk_passport: ["جواز السفر", "Passport"],
  idk_residence: ["بطاقة السكن", "Residence card"], idk_ration: ["البطاقة التموينية", "Ration card"],
  id_import: ["استيراد صور", "Import photos"], id_sizes: ["المقاسات", "Sizes"], id_gray: ["أبيض وأسود", "Black & white"],
  id_clear: ["طلب جديد", "New order"], id_photos: ["الصور", "Photos"],
  id_photos_hint: ["اضغط الصور بالترتيب: وجه ثم ظهر. صور الزبون من الـ QR تظهر هنا تلقائياً.", "Click photos in order: front, then back. Photos sent by QR show up here."],
  id_no_photos: ["لا توجد صور بعد", "No photos yet"], id_cards: ["البطاقات", "Cards"], id_preview: ["الورقة", "Sheet"],
  id_reset: ["إعادة الترتيب", "Reset layout"], id_empty: ["اختر صور البطاقات", "Pick the card photos"],
  id_front: ["الوجه", "Front"], id_back: ["الظهر", "Back"], id_swap: ["تبديل", "Swap"], id_no_back: ["بلا ظهر", "No back"],
  id_wait_back: ["الصورة التالية تكون الظهر", "The next photo becomes the back"], id_check_crop: ["تحقق من القص", "Check the crop"],
  id_crop: ["تعديل القص", "Adjust crop"], id_flip: ["قلب 180°", "Turn 180°"], id_rotate: ["تدوير البطاقة", "Turn the card"],
  id_rot_left: ["تدوير 90° عكس عقارب الساعة", "Turn 90° counter-clockwise"], id_rot_right: ["تدوير 90° مع عقارب الساعة", "Turn 90° clockwise"], id_shadow: ["إزالة الظل", "Remove shadow"],
  id_crop_hint: ["اسحب النقاط الأربع إلى زوايا البطاقة.", "Drag the four points onto the card's corners."],
  id_pages: ["{n} ورقة", "{n} sheet(s)"], id_drag_hint: ["اسحب أي بطاقة لتحريكها، واضغطها للخيارات", "Drag any card to move it, click it for options"],
  id_split: ["الظهر بورقة ثانية", "Backs on a second sheet"], id_add_page: ["إضافة ورقة", "Add sheet"],
  id_copy: ["نسخ", "Copy"], id_paste: ["لصق", "Paste"], id_bigger: ["تكبير", "Bigger"], id_smaller: ["تصغير", "Smaller"],
  id_move: ["تحريك (1 ملم)", "Move (1 mm)"], id_del_page: ["حذف الورقة", "Delete sheet"],
  id_to_page: ["نقل إلى ورقة", "Move to sheet"], id_copies: ["عدد النسخ من هذه البطاقة", "Copies of this card"],
  id_jpg_hint: ["حفظ الورقة كصورة JPG للموبايل", "Save the sheet as a JPG picture for a phone"],
  id_jpg_ok: ["تم حفظ {n} صورة JPG في الملفات", "{n} JPG picture(s) saved to Files"],
  id_split_print: ["اطبعها على الوجهين (الحافة الطويلة)", "Print it two-sided (long edge)"],
  id_pdf_ok: ["تم حفظ ملف PDF في الملفات", "PDF saved to Files"],
  id_sizes_hint: ["المقاس بالملّيمتر (العرض × الارتفاع). قِس بطاقة السكن والتموينية بالمسطرة.", "Size in mm (width × height). Measure the residence and ration cards with a ruler."],
  id_orig: ["ألوان الأصل", "Original colours"],
  id_front_at: ["مكان الوجه", "Front side"], id_right: ["يمين", "Right"], id_left: ["يسار", "Left"],
  id_cut: ["خطوط القص", "Cut lines"], id_cmp: ["قبل وبعد", "Before / after"],
  id_cmp_before: ["الصورة الأصلية", "Original photo"], id_cmp_after: ["البطاقة كما تُطبع", "Card as printed"],
  id_auto: ["كشف تلقائي", "Find card"], id_snap: ["ضبط دقيق على الحواف", "Snap to edges"],
  id_auto_ok: ["تم العثور على البطاقة", "Card found"], id_auto_check: ["تم اقتراح الحدود؛ راجع الزوايا", "Edges suggested; check the corners"],
  id_auto_none: ["لم يتم العثور على البطاقة؛ اسحب الزوايا يدوياً", "No card found; drag the corners by hand"],
  id_snap_ok: ["تم ضبط الزوايا على حواف البطاقة", "Corners snapped onto the card's edges"],
  q_ok: ["جودة جيدة للطباعة", "Good for printing"], q_cut: ["قد تكون البطاقة مقصوصة من حافة الصورة", "The card may be cut off by the photo's edge"],
  q_dpi_bad: ["الدقة واطئة جداً (~{dpi} DPI)؛ صوّر أقرب", "Resolution far too low (~{dpi} DPI); shoot closer"],
  q_dpi: ["الدقة واطئة للطباعة (~{dpi} DPI)", "Resolution low for print (~{dpi} DPI)"],
  q_blur_bad: ["الصورة مهزوزة؛ أعد التصوير", "Photo is blurred; retake it"], q_blur: ["الصورة غير حادة كفاية", "Photo is not sharp enough"],
  q_glare: ["لمعان أو إضاءة زايدة", "Glare or too much light"], q_dark: ["الإضاءة ضعيفة", "Too dark"], q_flat: ["التباين قليل", "Low contrast"],
  id_spacing: ["التباعد", "Spacing"], id_margin: ["هامش الورقة", "Page margin"], id_gap: ["بين البطاقات", "Between cards"],
  id_tune: ["ضبط الصورة", "Adjust image"], id_bright: ["السطوع", "Brightness"], id_contrast: ["التباين", "Contrast"],
  id_color: ["الألوان", "Colour"], id_trim: ["قص الحواف", "Trim edges"],
  id_trim_hint: ["يزيل خطاً أسود أو خلفية بقيت على حافة البطاقة. المقاس يبقى كما هو.", "Removes a dark line or background left on the card's edge. The size stays the same."],
  log_jobs: ["المهام", "Jobs"], log_sheets: ["الأوراق", "Sheets"], log_faces: ["الأوجه المطبوعة", "Printed faces"],
  log_color_mono: ["أوراق ملوّن / أبيض وأسود", "Colour / B&W sheets"], log_income: ["الإيراد التقديري", "Estimated income"],
  log_by_printer: ["حسب الطابعة", "By printer"], log_by_day: ["حسب اليوم", "By day"], log_day: ["اليوم", "Day"],
  log_all: ["كل مهام الطباعة", "All print jobs"], log_file: ["الملف", "File"], log_state: ["الحالة", "State"], log_time: ["الوقت", "Time"],
  log_hint: ["الإيراد محسوب بأسعار الحاسبة الحالية. المهام الملغاة لا تُحسب.", "Income uses the current calculator prices. Cancelled jobs are not counted."],
  import: ["استيراد ملفات", "Import files"], simulated: ["وضع المحاكاة", "Simulation mode"],
  simulated_hint: ["لا توجد طابعة حقيقية؛ الطباعة تُحفظ كملفات PDF في مجلد المخرجات.", "No real printer; prints are saved as PDFs in the outputs folder."],
  th_glass: ["زجاجي", "Glass"], th_light: ["فاتح", "Light"], th_dark: ["داكن", "Dark"], th_system: ["الجهاز", "System"],
  drop_here: ["أفلت الملفات هنا للاستيراد", "Drop files to import"],
  // common
  cancel: ["إلغاء", "Cancel"], close: ["إغلاق", "Close"], confirm: ["تأكيد", "Confirm"], save: ["حفظ", "Save"],
  delete: ["حذف", "Delete"], rename: ["إعادة تسمية", "Rename"], open: ["فتح", "Open"], yes: ["نعم", "Yes"], no: ["لا", "No"],
  pages: ["صفحة", "pages"], working: ["جارٍ التنفيذ…", "Working…"], new_name: ["الاسم الجديد", "New name"],
  kind_image: ["صورة", "Image"], none: ["— لا شيء —", "— none —"],
  // dashboard
  printer_status: ["حالة الطابعات", "Printer status"], g_engine: ["ترتيب الطابعة", "Printer setup"],
  g_general: ["عام", "General"], price: ["السعر", "Price"], recent_jobs: ["آخر مهام الطباعة", "Recent print jobs"],
  recent_files: ["آخر الملفات", "Recent files"], no_jobs: ["لا توجد مهام طباعة بعد", "No print jobs yet"],
  no_printers: ["لم يتم العثور على طابعات مثبتة في Windows", "No printers installed in Windows"],
  no_files: ["لا توجد ملفات بعد", "No files yet"],
  settings: ["الإعدادات", "Settings"], language: ["اللغة", "Language"], theme: ["المظهر", "Theme"],
  set_startup: ["تشغيل CopyPro مع Windows", "Start CopyPro with Windows"],
  set_startup_d: ["يبدأ مخفياً جنب الساعة وجاهزاً لاستقبال التلغرام والواتساب", "Starts hidden next to the clock, ready to receive files"],
  set_tray: ["الإغلاق يخفي البرنامج جنب الساعة", "Closing hides to the tray"],
  set_tray_d: ["الاستقبال يستمر حتى لو أغلقت النافذة", "Receiving continues when the window is closed"],
  set_sim: ["وضع المحاكاة دائماً", "Always use simulation"],
  set_sim_d: ["الطباعة تُحفظ PDF في مجلد المخرجات بدل الورق", "Prints are saved as PDFs instead of paper"],
  data_folder: ["مجلد البيانات", "Data folder"], outputs_folder: ["مجلد المخرجات", "Outputs folder"],
  office: ["تحويل Word وExcel وPowerPoint", "Office conversion"],
  office_ok: ["متوفر عبر {w}", "Available via {w}"], office_none: ["غير متوفر — ثبّت Microsoft Office أو LibreOffice", "Not available — install Microsoft Office or LibreOffice"],
  version: ["الإصدار", "Version"], settings_saved: ["تم حفظ الإعدادات", "Settings saved"],
  // files
  sub_files: ["الملفات", "Files"], sub_log: ["سجل الاستلام", "Received log"], sub_print: ["الطباعة والطابور", "Printing and queue"],
  step_pick: ["اختر الملف", "Pick a file"], step_edit: ["راجع وعدّل", "Review and edit"], step_print: ["اطبع", "Print"],
  fl_hide: ["طيّ قائمة الملفات", "Collapse file list"], fl_show: ["إظهار قائمة الملفات", "Show file list"],
  id_step_add: ["أضف البطاقات", "Add the cards"], id_step_crop: ["قص وحسّن", "Crop and enhance"], id_step_sheet: ["ورقة الطباعة", "Print sheet"],
  pst_work: ["قائمة الشغل", "Work list"], pst_all: ["كل الملفات", "All files"],
  pst_s_work: ["الشغل", "To do"], pst_s_new: ["جديد", "New"], pst_s_done: ["مطبوع", "Printed"], pst_s_all: ["الكل", "All"],
  printed_today: ["انطبعت اليوم", "Printed today"], old_show: ["عرض {n} مطبوعة أقدم من يوم", "Show {n} printed over a day ago"], old_hide: ["إخفاء المطبوعة الأقدم", "Hide older printed"], pst_new: ["غير المطبوعة", "Not printed"], pst_done: ["المطبوعة", "Printed"],
  set_autodel: ["حذف المطبوع تلقائياً", "Delete printed files"], set_autodel_d: ["الملف ينحذف بعد دقيقة من انتهاء طباعته، فقسم «انطبعت اليوم» يبقى فاضي والاستئناف بعد الانحشار ما يشتغل بعد الدقيقة", "A file is deleted a minute after it finishes printing, so «Printed today» stays empty and resuming after a jam stops working after that minute"],
  to_ids: ["نقل للهويات", "Move to ID cards"], to_ids_done: ["انتقلت لتبويب الهويات", "Moved to ID cards"],
  to_inbox: ["نقل للوارد", "Move to Inbox"], to_inbox_done: ["انتقلت للوارد", "Moved to Inbox"],
  st_new: ["جديد", "New"], st_printed: ["طُبع", "Printed"], new_n: ["{n} ملف ما انطبع بعد", "{n} file(s) not printed yet"],
  drop_title: ["اسحب الملفات هنا أو اضغط للاختيار", "Drag files here or click to choose"],
  supported: ["PDF، صور (JPG, PNG, TIFF, BMP, WEBP, GIF)، Word, Excel, PowerPoint, ODT, RTF, TXT, CSV", "PDF, images, Word, Excel, PowerPoint, ODT, RTF, TXT, CSV"],
  src_telegram_t: ["تلغرام ديسكتوب", "Telegram Desktop"], src_whatsapp_t: ["واتساب ديسكتوب", "WhatsApp Desktop"],
  tg_d: ["في تلغرام ديسكتوب: الإعدادات ← متقدم ← التنزيل التلقائي ← فعّل «الملفات». كل ملف يصل لهذا المجلد يدخل البرنامج.", "Telegram Desktop → Settings → Advanced → Automatic download → Files. Every file saved here enters CopyPro."],
  wa_d: ["كل ملف تنزّله من واتساب ديسكتوب إلى هذا المجلد يدخل البرنامج تلقائياً.", "Every file you download from WhatsApp Desktop into this folder enters CopyPro."],
  watch: ["مراقبة المجلد", "Watch folder"], change_folder: ["تغيير المجلد", "Change folder"],
  received_n: ["ملفات مستلمة: {n}", "Files received: {n}"], st_on: ["يعمل", "On"], st_off: ["متوقف", "Off"],
  search: ["بحث…", "Search…"], sort_by: ["ترتيب حسب", "Sort by"],
  sort_new: ["الأحدث", "Newest"], sort_old: ["الأقدم", "Oldest"], sort_name: ["الاسم", "Name"], sort_size: ["الحجم", "Size"],
  sort_pages: ["عدد الصفحات", "Pages"], sort_source: ["المصدر", "Source"],
  when_all: ["الكل", "All"], when_today: ["اليوم", "Today"], when_yesterday: ["أمس", "Yesterday"],
  when_week: ["هذا الأسبوع", "This week"], when_month: ["هذا الشهر", "This month"],
  day_sum: ["{n} ملف · {p} صفحة · {s}", "{n} files · {p} pages · {s}"],
  sel_n: ["محدد {n}", "{n} selected"], sel_none: ["إلغاء التحديد", "Clear"], sel_delete: ["حذف المحدد", "Delete selected"],
  sel_delete_q: ["حذف {n} ملف محدد من البرنامج؟", "Delete {n} selected files?"],
  sel_hint: ["انقر الملف لعرضه بجانب القائمة • حدّد بالمربع (الرقم = ترتيب الدمج والطباعة) • Shift لتحديد مجموعة", "Click a file to view it • tick boxes (number = order) • Shift for a range"],
  del_all: ["حذف كل الملفات", "Delete all files"],
  del_all_q: ["سيتم حذف <b>{n}</b> ملف من البرنامج نهائياً (ملفاتك الأصلية في الحاسبة أو الهاتف لا تتأثر). السجل يبقى للمراجعة. متأكد؟", "<b>{n}</b> files will be permanently removed from CopyPro (originals elsewhere are untouched). Continue?"],
  del_done: ["تم حذف {n} ملف", "{n} files deleted"],
  merge_sel: ["⧉ دمج في ملف واحد", "⧉ Merge into one file"], rot_left: ["تدوير يسار", "Rotate left"], rot_right: ["تدوير يمين", "Rotate right"],
  rot_180: ["قلب 180°", "Rotate 180°"], dup_pages: ["تكرار", "Duplicate"], del_pages: ["حذف الصفحات", "Delete pages"], undo: ["تراجع", "Undo"],
  confirm_delete_pages: ["حذف {n} صفحة من الملف؟ يمكنك التراجع.", "Delete {n} page(s)? You can undo."],
  nothing_to_undo: ["لا يوجد ما يمكن التراجع عنه", "Nothing to undo"], cannot_delete_all_pages: ["لا يمكن حذف كل الصفحات؛ احذف الملف بدلاً من ذلك", "Cannot delete every page; delete the file instead"],
  need_two_files: ["اختر ملفين على الأقل", "Select at least two files"],
  ist: ["شكل الوارد", "Inbox look"], ist_d: ["شكل قائمة الملفات في تبويب الوارد", "How the Inbox file list looks"],
  ist_1: ["رأس بنفسجي", "Purple header"], ist_2: ["داكن", "Dark"], ist_3: ["شريط المصدر", "Source stripe"],
  ist_4: ["مربعات كبيرة", "Big tiles"], ist_5: ["كبسولات", "Pills"], ist_6: ["جدول مخطط", "Striped table"],
  ist_7: ["عمودين", "Two columns"], ist_8: ["لون الحالة", "Status colour"], ist_9: ["أرقام كبيرة", "Big numbers"],
  ist_new: ["جديد", "New"], ist_done: ["مطبوع", "Printed"],
  cleanup: ["التنظيف التلقائي", "Auto-clean"], cleanup_d: ["حذف الملفات الأقدم من هذا العدد من الأيام (0 = إيقاف)", "Delete files older than this many days (0 = off)"],
  cleaned_n: ["التنظيف التلقائي حذف {n} ملف قديم", "Auto-clean removed {n} old file(s)"],
  presets: ["أزرار جاهزة", "Ready buttons"], preset_save: ["＋ حفظ الإعداد الحالي كزر", "＋ Save current setup as a button"],
  preset_name: ["اسم الزر", "Button name"], preset_ph: ["مثال: ملزمة وجهين أبيض وأسود", "e.g. Two-sided B&W handout"],
  preset_del_q: ["حذف الزر «{name}»؟", "Delete the “{name}” button?"], preset_hint: ["اضغط الزر يطبع الملف المختار بإعداده فوراً", "A button prints the selected file with its setup at once"],
  jb_reprint: ["⟳ اطبع مرة ثانية", "⟳ Print again"],
  set_openwith: ["«فتح بـ CopyPro» في Windows", "“Open with CopyPro” in Windows"],
  set_openwith_d: ["ضغط يمين على أي ملف PDF أو صورة أو Word ← «فتح بـ CopyPro»", "Right-click any PDF, image or Word file → “Open with CopyPro”"],
  opened_from_win: ["فُتح: {name}", "Opened: {name}"],
  print_sel: ["طباعة المحدد ({n})", "Print selected ({n})"], batch_t: ["طباعة {n} ملفات — لكل ملف إعداده", "Print {n} files — each with its own settings"],
  apply_all: ["تطبيق على الكل", "Apply to all"], col_range: ["الصفحات (فارغ = الكل)", "Pages (empty = all)"], col_sheets: ["الأوراق", "Sheets"],
  print_all: ["طباعة الكل", "Print all"], batch_sent: ["أُرسلت {n} ملفات للطباعة بالترتيب", "{n} files sent to print in order"],
  show_jobs: ["عرض المهام", "Show jobs"], order_lbl: ["طلب: {g} · ملف {i} من {n}", "Order: {g} · file {i} of {n}"],
  move_up: ["للأعلى", "Move up"], move_down: ["للأسفل", "Move down"], remove: ["إزالة من القائمة", "Remove from list"],
  col_file: ["الملف", "File"], col_pages: ["الصفحات", "Pages"], col_size: ["الحجم", "Size"], col_source: ["المصدر", "Source"],
  col_time: ["الوقت", "Time"], col_from: ["المرسل", "From"], col_state: ["الحالة", "Status"],
  no_match: ["لا توجد ملفات بهذا البحث", "No files match"],
  src_manual: ["يدوي", "Manual"], src_telegram: ["تلغرام", "Telegram"], src_whatsapp: ["واتساب", "WhatsApp"], src_tool: ["أداة", "Tool"],
  imported_n: ["تم استيراد {n} ملف", "Imported {n} file(s)"],
  new_from: ["وصل ملف ({src}): {name}", "New file ({src}): {name}"],
  dup_from: ["«{name}» موجود مسبقاً باسم «{old}» — لم يتكرر", "“{name}” already exists as “{old}”"],
  import_again: ["استورده مرة ثانية", "Import again"], converting: ["جاري تحويل «{name}» إلى PDF…", "Converting “{name}” to PDF…"],
  log_total: ["إجمالي المستورد", "Total imported"], log_today: ["اليوم", "Today"],
  log_in_ws: ["موجود في البرنامج", "In workspace"], log_deleted: ["محذوف", "Deleted"],
  log_dup: ["مكرر: {old}", "Duplicate: {old}"], log_err: ["خطأ: {e}", "Error: {e}"],
  log_empty: ["لا توجد عمليات استيراد مسجلة", "No imports recorded"],
  clear_log: ["مسح السجل", "Clear log"], clear_log_q: ["مسح سجل الاستيراد بالكامل؟ (الملفات نفسها لا تُحذف)", "Clear the whole import log? (files are not deleted)"],
  view: ["عرض", "View"], print: ["طباعة", "Print"],
  // viewer
  f_of: ["ملف {i} من {n}", "File {i} of {n}"], f_prev: ["الملف السابق", "Previous file"], f_next: ["الملف التالي", "Next file"],
  pick_file: ["استورد ملفاً أو اختر واحداً من تبويب الوارد", "Import a file or pick one in Inbox"],
  pg_sel_n: ["صفحات محددة: {n}", "Selected pages: {n}"], select_all: ["تحديد الكل", "Select all"],
  page_of: ["صفحة {i} من {n}", "Page {i} of {n}"], prev: ["السابقة", "Previous"], next: ["التالية", "Next"],
  pg_hint: ["انقر لتحديد صفحات للطباعة • نقرتان للمعاينة الكبيرة", "Click to select pages to print • double-click to enlarge"],
  stack_t: ["أفقي ← عمودي (صفحتين)", "Landscape → portrait (2 up)"],
  stack_d: ["كل صفحتين أفقيتين توضعان واحدة فوق الأخرى على ورقة A4 عمودية. يتحوّل نفس الملف، وترجعه بزر «تراجع».", "Every two landscape pages go one above the other on a portrait A4 sheet. The same file is changed; Undo brings it back."],
  stack_done: ["تحوّل الملف: {n} صفحة ← {m} ورقة عمودية", "Converted: {n} pages → {m} portrait sheets"],
  preview_btn: ["معاينة قبل الطباعة", "Print preview"],
  preview_t: ["معاينة قبل الطباعة — نسخة واحدة", "Print preview — one copy"],
  preview_sheet: ["ورقة {n}", "Sheet {n}"], preview_front: ["وجه", "Front"], preview_back: ["ظهر", "Back"],
  preview_info: ["{s} ورقة · {f} وجه مطبوع لكل نسخة", "{s} sheets · {f} printed faces per copy"],
  jobs_toggle: ["إظهار/إخفاء المهام", "Show/hide jobs"], preview_big: ["تكبير", "Enlarge"],
  virt_show: ["▾ عرض الطابعات الافتراضية ({n})", "▾ Show virtual printers ({n})"],
  virt_hide: ["▴ إخفاء الطابعات الافتراضية", "▴ Hide virtual printers"],
  tools_pages: ["الصفحات", "Pages"], tools_file: ["أدوات", "Tools"],
  more: ["المزيد", "More"], dd_select: ["تحديد", "Select"], dd_rotate: ["تدوير", "Rotate"],
  qp_title: ["الطباعة", "Print"], qp_one: ["وجه واحد", "One side"], qp_two: ["وجهين", "Two sides"],
  qp_less: ["نسخة أقل", "One copy fewer"], qp_more: ["نسخة أكثر", "One copy more"], qp_adv: ["خيارات متقدمة", "More options"],
  qp_total: ["المجموع", "Total"], qp_print: ["طباعة", "Print"], qp_multi: ["{n} ملفات محددة", "{n} selected files"],
  qp_pages: ["{name} · {n} صفحات محددة", "{name} · {n} picked pages"],
  qp_multi_pages: ["{n} صفحة بالمجموع", "{n} pages in all"], qp_each: ["كل ملف بإعداده", "Each its own settings"],
  qp_price_label: ["السعر", "Price"], qp_price_hint: ["السعر المحسوب. تقدر تكتب سعراً آخر لهذا الزبون", "The computed price. Type another one for this customer"],
  qp_price_reset: ["رجوع للسعر المحسوب", "Back to the computed price"],
  qp_unit_face: ["الوجه بـ {p}", "{p} a side"], qp_unit_sheet: ["الورقة بـ {p}", "{p} a sheet"],
  grp_meta: ["{src} · {n} ملفات · {time}", "{src} · {n} files · {time}"], grp_meta_n: ["{n} ملفات · {time}", "{n} files · {time}"], grp_pick: ["تحديد الكل", "Pick all"], grp_unpick: ["إلغاء", "Unpick"],
  wiz_title: ["أهلاً بك في CopyPro", "Welcome to CopyPro"], wiz_s1: ["1. اسم المحل", "1. Shop name"],
  wiz_s2: ["2. أسعار الطباعة", "2. Print prices"], wiz_s3: ["3. الطابعة الأساسية", "3. Main printer"],
  wiz_name: ["اسم المحل", "Shop name"], wiz_name_ph: ["مثلاً: مكتب الهمام للاستنساخ", "e.g. Al-Hammam Copy Shop"],
  wiz_name_hint: ["يظهر تحت اسم البرنامج. تقدر تتركه فارغ.", "Shown under the app name. You can leave it empty."],
  wiz_mono1: ["أسود · وجه واحد (للوجه)", "B&W · one side (per side)"], wiz_mono2: ["أسود · وجهين (للورقة)", "B&W · two sides (per sheet)"],
  wiz_color1: ["ملوّن · وجه واحد (للوجه)", "Colour · one side (per side)"], wiz_color2: ["ملوّن · وجهين (للورقة)", "Colour · two sides (per sheet)"],
  wiz_price_hint: ["بالـ {c}. تقدر تغيّرها بعدين من الإعدادات ← الحاسبة.", "In {c}. Change them later in Settings."],
  wiz_printer_hint: ["الطباعة تروح لهذي الطابعة إذا ما اخترت غيرها.", "Printing goes here unless you pick another."],
  wiz_no_printer: ["ما لقيت طابعة. وصّل الطابعة وشغّلها، وتقدر تختارها بعدين من الإعدادات.", "No printer found. Connect it and pick it later in Settings."],
  wiz_skip: ["تخطي", "Skip"], wiz_back: ["السابق", "Back"], wiz_next: ["التالي", "Next"], wiz_finish: ["إنهاء", "Finish"],
  wiz_done: ["تمام، CopyPro جاهز للشغل", "Done: CopyPro is ready"],
  upd_available: ["تحديث {v} متوفر", "Update {v} available"],
  upd_q: ["تحديث CopyPro من {now} إلى {v}؟ البرنامج يتسكّر دقيقة ويرجع ينفتح لحاله.", "Update CopyPro from {now} to {v}? It closes for about a minute and opens again by itself."],
  upd_busy: ["⚠ في طباعة شغّالة الآن. انتظر لحد ما تخلص قبل التحديث.", "⚠ Something is printing now. Wait until it finishes."],
  upd_go: ["تحديث الآن", "Update now"], upd_downloading: ["جاري تنزيل التحديث والتحقق منه…", "Downloading and checking the update…"],
  upd_closing: ["التحديث جاهز: البرنامج يتسكّر ويرجع ينفتح", "Update ready: CopyPro closes and opens again"],
  upd_dev: ["التحديث نزل وتحقق، بس هذي نسخة تطوير فما يتثبّت", "Downloaded and checked; not installed in a development copy"],
  update_offline: ["ما يوصل لخادم التحديثات (الإنترنت؟)", "Can't reach the update server (internet?)"],
  update_bad_release: ["التحديث المنشور ناقص أو غير صحيح، ما ينزل", "The published update is incomplete or wrong; not installed"],
  update_bad_file: ["ملف التحديث ما يطابق البصمة، رفضته وما ثبّته", "The update file does not match its checksum; refused"],
  update_none: ["ماكو تحديث", "No update"],
  zoom: ["حجم الصفحات", "Page size"], zoom_in: ["تكبير الصفحات", "Bigger pages"], zoom_out: ["تصغير الصفحات", "Smaller pages"], wheel: ["عجلة الماوس", "mouse wheel"],
  resize_hint: ["اسحب لتكبير أو تصغير النافذة · ضغطتين ترجّعها لحجمها الأصلي", "Drag to resize · double-click resets"],
  sel_bar: ["الملفات المحددة", "Selected files"], merge_short: ["دمج", "Merge"], tab_printing: ["يطبع {d} من {n}", "Printing {d} of {n}"],
  sb_printers: ["{n} من {all} طابعات جاهزة", "{n} of {all} printers ready"], sb_phone_on: ["استقبال الموبايل شغّال", "Phone upload on"],
  sb_phone_off: ["استقبال الموبايل مطفأ", "Phone upload off"], sb_queue: ["بالطابور: {n}", "In queue: {n}"],
  g_look: ["المظهر واللغة", "Look & language"], theme: ["المظهر", "Theme"], language: ["اللغة", "Language"],
  preview_file: ["معاينة", "Preview"], preview_file_d: ["عرض الملف بحجم كبير صفحة صفحة (أو نقرتين على أي صفحة)", "View the file large, page by page (or double-click a page)"],
  src_mobile: ["موبايل", "Phone"],
  clean_t: ["تنظيف", "Clean up"], clean_d: ["تبييض الخلفية، إزالة الظل، عكس الصفحات السوداء", "Whiten paper, remove shadows, invert dark pages"],
  clean_whiten: ["تبييض الخلفية", "Whiten paper"], clean_shadow: ["إزالة الظل", "Remove shadow"], clean_invert: ["عكس الألوان", "Invert"],
  clean_whiten_d: ["الخلفية الرمادية أو الصفراء أو المسح الداكن تصير بيضاء، والكتابة سوداء واضحة.", "Grey/yellow paper and dark scans become white, text stays black."],
  clean_shadow_d: ["ظل اليد أو الموبايل يختفي وتتساوى الإضاءة، والألوان تبقى كما هي.", "Hand/phone shadows disappear; colours stay."],
  clean_invert_d: ["الصفحات السوداء بكتابة بيضاء تصير بيضاء بكتابة سوداء: توفير كبير بالحبر.", "White-on-black pages become black-on-white: saves a lot of ink."],
  clean_sel: ["الصفحات المحددة ({n})", "Selected pages ({n})"], clean_all: ["كل الصفحات ({n})", "All pages ({n})"],
  clean_apply: ["تطبيق", "Apply"], clean_done: ["تم التنظيف — تقدر ترجع بزر «تراجع»", "Cleaned — Undo brings it back"],
  clean_auto: ["ذكي (تلقائي)", "Smart (auto)"],
  clean_auto_d: ["الذكاء الاصطناعي يختار لكل صفحة: الصفحة السوداء تنعكس، الملوّنة يروح ظلها وتبقى ألوانها، والباقي يتبيّض.", "AI picks per page: dark pages are inverted, colour pages lose their shadow and keep colours, the rest is whitened."],
  clean_used: ["اختار: {m}", "Picked: {m}"],
  clean_omnifix: ["تحسين خارق", "Omnifix"],
  clean_omnifix_d: ["تحسين كامل بنقرة واحدة: يكتشف الورقة ويقصّها، يعدّل الميلان، يبيّض الخلفية ويزيل الظل والبقع، ويقوّي الكتابة الباهتة.", "One-tap full clean-up: finds and crops the sheet, straightens tilt, whitens the paper, removes shadows and specks, and darkens faint text."],
  clean_this: ["هذه الصفحة", "This page"], clean_next: ["تطبيق وانتقل للتالية", "Apply and next"],
  clean_page: ["صفحة {i} من {n}", "Page {i} of {n}"], clean_prev_p: ["الصفحة السابقة", "Previous page"], clean_next_p: ["الصفحة التالية", "Next page"],
  clean_ai: ["الذكاء الاصطناعي", "AI"], clean_fix: ["تحسين", "Improve"], clean_cut: ["القص", "Crop"],
  clean_crop_auto: ["كشف الورقة وقصها", "Find and cut the sheet"], clean_crop_none: ["بلا قص", "No crop"],
  clean_crop_d: ["يشيل الطاولة والإيد من صورة الموبايل ويعدّل الزاوية. اسحب النقاط الأربع بصورة «قبل» إذا تريد تعدّل القص.", "Removes the table and hand from a phone photo and squares it up. Drag the 4 dots on «before» to adjust."],
  clean_no_paper: ["ما لقيت حواف ورقة — اسحب النقاط بنفسك", "No sheet edges found — drag the dots yourself"],
  clean_deskew: ["تعديل الميلان", "Straighten tilt"], clean_despeckle: ["إزالة البقع والنقاط", "Remove specks"],
  clean_bold: ["تقوية الكتابة الباهتة", "Darken faint text"], clean_keep_color: ["حفظ الختم والقلم الأزرق (ألوان)", "Keep stamps and blue pen (colour)"],
  clean_holes: ["إزالة ثقوب الكلابسة", "Remove punch holes"], clean_strength: ["القوة", "Strength"],
  clean_same: ["نفس القص لكل الصفحات", "Same crop for all pages"], clean_fit: ["على ورقة A4", "Put on A4"],
  clean_angle: ["تم تعديل الميلان {a}°", "Straightened {a}°"], clean_reset_q: ["رجوع للقص التلقائي", "Back to automatic crop"],
  s_pct: ["نسبة مخصصة %", "Custom %"],
  view_list: ["عرض كقائمة", "List view"], view_cards: ["عرض كبطاقات", "Card view"],
  save_as: ["حفظ باسم", "Save as"], saved_n: ["انحفظ {n} ملف", "Saved {n} file(s)"],
  srct_all: ["الكل", "All"], srct_mobile: ["الموبايل", "Phone"], srct_telegram: ["التلغرام", "Telegram"],
  srct_whatsapp: ["الواتساب", "WhatsApp"], srct_pc: ["الحاسبة", "This PC"],
  drop_btn: ["استقبال من الموبايل", "Receive from phones"], drop_t: ["استقبال الملفات من موبايل الزبون", "Receive files from customers' phones"],
  drop_on: ["تشغيل الاستقبال", "Receiving on"], drop_on_d: ["الزبون يمسح الرمز ويرسل ملفاته بدون رمز دخول. يقدر يرسل فقط: لا يطبع ولا يشوف ملفات غيره.", "Customers scan the code and send files, no PIN. Upload only: they cannot print or see other files."],
  drop_daily: ["الرابط يتغيّر كل يوم", "New link every day"], drop_daily_d: ["الرابط القديم يتوقف كل منتصف ليل. الورقة المعلّقة تحتاج طباعة من جديد كل يوم.", "Yesterday's link stops at midnight; a printed sign must be reprinted daily."],
  drop_poster: ["ورقة للتعليق", "Sign to hang"], drop_poster_ok: ["ورقة الـ QR جاهزة في مركز الطباعة", "QR sign ready in the print center"],
  drop_new: ["رابط جديد", "New link"], drop_new_q: ["الرابط القديم والورقة المطبوعة سيتوقفان. متأكد؟", "The old link and printed sign will stop working. Continue?"],
  drop_hint: ["الموبايل لازم يكون على واي فاي المحل. إذا تغيّر عنوان الحاسبة في الشبكة، اطبع الورقة من جديد.", "Phones must be on the shop Wi-Fi. If this PC's network address changes, print the sign again."],
  drop_got: ["وصل من {who}: {name}", "From {who}: {name}"],
  qr_missing: ["مكتبة رسم الـ QR غير مثبّتة (segno).", "The QR library (segno) is not installed."], drop_off: ["الاستقبال مطفأ", "Receiving is off"], copy: ["نسخ", "Copy"], copied: ["تم النسخ", "Copied"],
  g_mobile: ["الموبايل", "Phone"],
  mob_on: ["تشغيل صفحة الموبايل", "Phone page"],
  mob_on_d: ["ترسل الملفات من الموبايل وتطبع وتتابع المهام، على نفس شبكة الواي فاي", "Send files from a phone, print and follow jobs, on the same Wi-Fi"],
  mob_open: ["افتح هذا العنوان في متصفح الموبايل:", "Open this address in the phone's browser:"],
  mob_pin: ["رمز الدخول", "PIN"], mob_new_pin: ["رمز جديد", "New PIN"],
  mob_new_pin_q: ["الموبايلات المتصلة ستحتاج الرمز الجديد. متأكد؟", "Connected phones will need the new PIN. Continue?"],
  mob_steps: ["بعد فتحها: من قائمة المتصفح اختر «إضافة إلى الشاشة الرئيسية» حتى تصير أيقونة مثل التطبيق. أول مرة قد يسألك Windows عن جدار الحماية: اختر «سماح» للشبكات الخاصة.",
    "Then use the browser menu → “Add to Home screen” to get an app icon. The first time, Windows Firewall may ask: allow it on private networks."],
  mob_no_net: ["لم أجد شبكة. اربط الحاسبة بالواي فاي أو الكابل.", "No network found. Connect this PC to Wi-Fi or a cable."],
  port_in_use: ["المنفذ مشغول ببرنامج آخر", "The port is used by another program"],
  stack_note: ["تنبيه: في هذا الملف صفحات عمودية، ستظهر مصغّرة.", "Note: this file has portrait pages; they will be shrunk."],
  stack_btn: ["تحويل الآن", "Convert now"], before: ["قبل", "Before"], after: ["بعد", "After"],
  cmp_t: ["ضغط الملف", "Compress file"], cmp_d: ["تصغير حجم الملف بإعادة ضغط الصور.", "Make the file smaller by recompressing images."],
  cmp_light: ["خفيف (أفضل جودة)", "Light (best quality)"], cmp_medium: ["متوسط (موصى به)", "Medium (recommended)"], cmp_strong: ["قوي (أصغر حجم)", "Strong (smallest)"],
  cmp_btn: ["ضغط", "Compress"], cmp_done: ["تم الضغط: {a} ← {b}", "Compressed: {a} → {b}"], cmp_none: ["الملف مضغوط أصلاً، لم يتغير الحجم", "Already compact; size unchanged"],
  img_t: ["صور إلى PDF", "Images to PDF"], img_d: ["كل صورة في ورقة A4 مستقلة (الاتجاه حسب الصورة). تُستخدم الصور المحددة ✓ في تبويب الوارد بترتيب التحديد، أو الصورة المفتوحة.", "Each image on its own A4 sheet. Uses the ticked images (tick order) or the open image."],
  img_btn: ["تحويل {n} صورة", "Convert {n} image(s)"], use_result: ["تم وتحديد الملف الجديد", "Done; the new file is selected"],
  print_this: ["طباعة هذا الملف", "Print this file"],
  // print
  print_center: ["مركز الطباعة", "Print center"], what_to_print: ["ماذا أطبع؟", "What to print"],
  pr_current: ["الملف المختار: {name}", "Selected file: {name}"], pr_multi: ["الملفات المحددة ✓ ({n})", "Ticked files ({n})"],
  printer: ["الطابعة", "Printer"], sim_printer: ["محاكاة — حفظ PDF", "Simulation — save PDF"],
  paper: ["حجم الورق", "Paper"], orientation: ["الاتجاه", "Orientation"], o_auto: ["تلقائي", "Auto"], o_portrait: ["عمودي", "Portrait"], o_landscape: ["أفقي", "Landscape"],
  color: ["الألوان", "Color"], c_mono: ["أبيض وأسود", "Black & white"], c_color: ["ملون", "Color"],
  duplex: ["الوجهين", "Sides"], d_none: ["وجه واحد", "One side"], d_long: ["وجهان (الحافة الطويلة)", "Two sides (long edge)"], d_short: ["وجهان (الحافة القصيرة)", "Two sides (short edge)"], d_two: ["وجهين", "Two-sided"],
  page_range: ["نطاق الصفحات", "Pages"], r_all: ["كل الصفحات", "All pages"], r_custom: ["نطاق مخصص", "Custom range"], r_list: ["المحددة في المستعرض ({n})", "Selected in viewer ({n})"],
  range_ph: ["مثال: 1-3,5,8", "e.g. 1-3,5,8"], copies: ["عدد النسخ", "Copies"], collate: ["ترتيب النسخ (1،2،3 ثم 1،2،3)", "Collate copies"],
  scale: ["المقياس", "Scale"], s_auto: ["تلقائي (الحجم الحقيقي إن أمكن)", "Auto (actual size if it fits)"], s_fit: ["ملاءمة للورقة", "Fit to paper"], s_actual: ["الحجم الحقيقي 100%", "Actual size 100%"],
  separator: ["فصل كل ملف بورقة بيضاء", "Blank sheet between files"],
  summary: ["ملخص المهمة", "Job summary"], sheets_n: ["{n} ورقة", "{n} sheet(s)"], faces_n: ["{n} وجه مطبوع", "{n} printed face(s)"],
  send: ["إرسال إلى الطابعة", "Send to printer"], job_sent: ["تم إرسال المهمة", "Job sent"],
  not_supported: ["غير مدعوم في هذه الطابعة", "not supported by this printer"],
  printers_t: ["الطابعات", "Printers"], default_printer: ["الافتراضية", "Default"], set_default: ["تعيين كافتراضية", "Set as default"],
  test_page: ["صفحة اختبار", "Test page"], default_set: ["تم تعيين الطابعة الافتراضية", "Default printer set"],
  driver: ["التعريف", "Driver"], port: ["المنفذ", "Port"], queue_n: ["في الانتظار: {n}", "Queued: {n}"],
  caps: ["الخصائص", "Capabilities"], cap_duplex: ["وجهين", "Duplex"], cap_color: ["ألوان", "Color"], cap_mono: ["أبيض وأسود فقط", "B&W only"],
  conn_usb: ["USB", "USB"], conn_network: ["شبكة", "Network"], conn_virtual: ["افتراضية", "Virtual"], conn_parallel: ["منفذ محلي", "Local port"], conn_other: ["أخرى", "Other"],
  state_ready: ["جاهزة", "Ready"], state_busy: ["مشغولة", "Busy"], state_problem: ["تحتاج انتباه", "Needs attention"],
  printers_note: ["ظهور الطابعة لا يعني أنها جاهزة: قد تكون مطفأة أو بلا ورق. تفاصيل الحبر والأخطاء تعتمد على تعريف الطابعة.", "A listed printer is not necessarily ready. Ink/error details depend on the driver."],
  // printer flags
  st_paused: ["متوقفة مؤقتاً", "Paused"], st_error: ["خطأ", "Error"], st_deleting: ["جارٍ الحذف", "Deleting"], st_paper_jam: ["انحشار ورق", "Paper jam"],
  st_paper_out: ["نفد الورق", "Out of paper"], st_manual_feed: ["تغذية يدوية", "Manual feed"], st_paper_problem: ["مشكلة ورق", "Paper problem"],
  st_offline: ["غير متصلة", "Offline"], st_busy: ["مشغولة", "Busy"], st_printing: ["تطبع", "Printing"], st_output_bin_full: ["درج الإخراج ممتلئ", "Output bin full"],
  st_not_available: ["غير متاحة", "Not available"], st_waiting: ["بانتظار", "Waiting"], st_processing: ["معالجة", "Processing"],
  st_initializing: ["تهيئة", "Initializing"], st_warming_up: ["تسخين", "Warming up"], st_toner_low: ["الحبر منخفض", "Toner low"],
  st_no_toner: ["نفد الحبر", "No toner"], st_user_intervention: ["تحتاج تدخل", "Needs intervention"], st_door_open: ["الغطاء مفتوح", "Door open"], st_power_save: ["توفير طاقة", "Power save"],
  // jobs
  jobs_t: ["مهام الطباعة", "Print jobs"], j_queued: ["في الدور", "Queued"], j_sending: ["جارٍ الإرسال", "Sending"], j_in_queue: ["في قائمة Windows", "In Windows queue"],
  j_printing: ["تطبع الآن", "Printing"], j_paused: ["متوقفة مؤقتاً", "Paused"], j_attention: ["تحتاج انتباه", "Needs attention"], j_completed: ["اكتملت", "Completed"],
  j_error: ["فشلت", "Failed"], j_cancelled: ["أُلغيت", "Cancelled"],
  jb_sheet: ["ورقة {d} من {n}", "Sheet {d} of {n}"], jb_part: ["الجزء {p}/{n}", "Part {p}/{n}"], jb_left: ["متبقي ~{t}", "~{t} left"],
  jb_rate: ["{r} ورقة/دقيقة", "{r} sheets/min"], jb_pause: ["إيقاف مؤقت", "Pause"], jb_resume: ["متابعة", "Resume"], jb_cancel: ["إلغاء", "Cancel"],
  jb_restart: ["استئناف من ورقة…", "Resume from sheet…"], jb_restart_t: ["استئناف بعد انحشار الورق", "Resume after a paper jam"],
  jb_restart_d: ["اكتب رقم أول ورقة لم تطلع صحيحة. سيلغي البرنامج الباقي من الطابعة ويكمل من هذه الورقة.", "Enter the first sheet that did not come out right. CopyPro clears the rest and continues from there."],
  jb_sheet_no: ["رقم الورقة", "Sheet number"], jb_output: ["عرض ناتج المحاكاة", "View simulated output"],
  eng_gdi: ["عادي", "Driver"], eng_pcl: ["PCL سريع", "Fast PCL"], eng_ps: ["PostScript", "PostScript"], eng_pdf: ["PDF مباشر", "Direct PDF"], eng_sim: ["محاكاة", "Simulation"],
  fast_engine_failed: ["الطباعة السريعة لم تنجح، استُخدم التعريف العادي", "Fast engine failed, used the driver"],
  timeout: ["انتهت مهلة المتابعة (أُرسلت)", "Tracking timed out (sent)"],
  // engine settings
  engine_t: ["محرّك الطباعة والجودة", "Print engine & quality"],
  set_engine: ["الطباعة السريعة (لغة الطابعة)", "Fast printing (printer language)"],
  set_engine_d: ["بدل تحويل كل صفحة لصورة كبيرة، يرسل البرنامج الملف بلغة الطابعة نفسها فتبدأ الطباعة فوراً. جرّب صفحة اختبار أولاً — إذا طلعت صحيحة فعّلها. إذا فشلت يرجع البرنامج تلقائياً للتعريف العادي.", "The job is sent in the printer's own language. Print a test page first; on failure CopyPro falls back to the driver."],
  set_engine_gdi: ["عادي (تعريف Windows)", "Normal (Windows driver)"], set_engine_pcl: ["PCL — أبيض وأسود سريع", "PCL — fast B&W"],
  set_engine_ps: ["PostScript", "PostScript"], set_engine_pdf: ["PDF مباشر (الأسرع)", "Direct PDF (fastest)"],
  set_suggest: ["المقترح حسب تعريف «{p}»: {l}", "Suggested for “{p}”: {l}"], set_nosuggest: ["تعريف «{p}» لا يذكر PCL أو PostScript — جرّب PDF أو PCL", "“{p}” mentions no PCL/PostScript — try PDF or PCL"],
  set_test_q: ["طلعت صفحة الاختبار ({l}) صحيحة؟ (نص واضح، مسطرة 10 سم بالضبط)", "Did the {l} test page print correctly? (clear text, exactly 10 cm ruler)"],
  set_test_yes: ["نعم، فعّلها", "Yes, enable"],
  set_chunk: ["حجم الدفعة (ورقة)", "Part size (sheets)"], set_chunk_d: ["الملفات الكبيرة تُرسل على دفعات؛ إذا انحشر الورق تكمل من آخر ورقة.", "Big jobs go in parts; after a jam you continue from the last sheet."],
  max_dpi: ["دقة الطباعة القصوى (DPI)", "Max print resolution (DPI)"], dpi_hint: ["300 مناسبة لمعظم الطابعات؛ 600 أبطأ وأدق للصور.", "300 suits most printers; 600 is slower but sharper."],
  // calculator
  calc: ["الحاسبة", "Calculator"], calc_auto: ["من أمر الطباعة", "From print job"], calc_manual: ["يدوي", "Manual"],
  calc_line_mono1: ["عادي — وجه واحد", "B&W — one side"], calc_line_mono2: ["عادي — وجهين (ورقة)", "B&W — two sides (sheet)"],
  calc_line_color1: ["ملون — وجه واحد", "Color — one side"], calc_line_color2: ["ملون — وجهين (ورقة)", "Color — two sides (sheet)"],
  calc_lamination: ["تغليف", "Lamination"], calc_spiral: ["سبايرول", "Spiral binding"], calc_extra: ["إضافي / خصم (−)", "Extra / discount (−)"],
  calc_total: ["المبلغ الكلي", "Total"], calc_exact: ["قبل التقريب: {v}", "Before rounding: {v}"], calc_rounded: ["مقرّب لأقرب 250", "rounded to nearest 250"],
  calc_copy: ["نسخ المبلغ", "Copy total"], calc_copied: ["تم نسخ المبلغ", "Total copied"], calc_reset: ["تصفير", "Reset"],
  calc_prices: ["الأسعار", "Prices"], pr_title: ["أسعار المكتب", "Shop prices"],
  pr_mono1: ["سعر الوجه — عادي", "One side — B&W"], pr_mono2: ["سعر الوجهين — عادي (للورقة)", "Two sides — B&W (per sheet)"],
  pr_color1: ["سعر الوجه — ملون", "One side — color"], pr_color2: ["سعر الوجهين — ملون (للورقة)", "Two sides — color (per sheet)"],
  pr_lamination: ["سعر التغليف", "Lamination price"], pr_spiral: ["سعر السبايرول", "Spiral price"], pr_currency: ["العملة", "Currency"],
  pr_saved: ["تم حفظ الأسعار", "Prices saved"], calc_from: ["محسوب من: {s}", "From: {s}"], calc_no_job: ["اختر ملفاً في مركز الطباعة ليُحسب تلقائياً", "Choose a file in the print center"],
  // errors
  file_not_found: ["الملف غير موجود", "File not found"], file_auto_deleted: ["الملف انحذف تلقائياً بعد الطباعة، فما يكدر يكمل. أطفئ «حذف المطبوع تلقائياً» بالإعدادات إذا تحتاج الاستئناف.", "The file was deleted automatically after printing, so this cannot resume. Turn off «Delete printed files» if you need resuming."], invalid_pdf: ["ملف PDF تالف أو غير صالح", "Invalid or damaged PDF"],
  encrypted_pdf: ["ملف PDF محمي بكلمة مرور", "PDF is password-protected"], invalid_image: ["الصورة غير صالحة", "Invalid image"],
  unsupported_type: ["نوع الملف غير مدعوم", "Unsupported file type"],
  office_not_available: ["لتحويل ملفات Word/Excel/PowerPoint يجب تثبيت Microsoft Office أو LibreOffice", "Install Microsoft Office or LibreOffice to convert Office files"],
  convert_failed: ["فشل تحويل الملف إلى PDF", "Conversion to PDF failed"],
  page_out_of_range: ["رقم صفحة خارج النطاق", "Page number out of range"], bad_page_range: ["صيغة نطاق الصفحات غير صحيحة", "Invalid page range"],
  no_pages_selected: ["لم يتم تحديد صفحات", "No pages selected"], need_images: ["اختر صوراً (✓) من تبويب الوارد", "Tick images in Inbox"],
  printer_not_found: ["الطابعة غير موجودة", "Printer not found"], paper_not_supported: ["حجم الورق غير مدعوم في هذه الطابعة", "Paper size not supported by this printer"],
  duplex_not_supported: ["الطباعة على الوجهين غير مدعومة في هذه الطابعة", "This printer does not support two-sided printing"],
  printer_is_mono: ["الطابعة أبيض وأسود فقط؛ ستُطبع بدون ألوان", "Printer is black & white only"],
  printer_offline: ["الطابعة غير متصلة حالياً؛ ستبقى المهمة في قائمة الانتظار", "Printer is offline; the job will wait in the queue"],
  bad_copies: ["عدد النسخ يجب أن يكون بين 1 و999", "Copies must be 1–999"], job_not_found: ["المهمة غير موجودة", "Job not found"],
  bad_choice: ["قيمة غير مسموحة", "Value not allowed"], bad_value: ["قيمة غير صحيحة", "Invalid value"], bad_name: ["اسم غير صالح", "Invalid name"],
  folder_not_found: ["المجلد غير موجود", "Folder not found"], internal: ["خطأ داخلي", "Internal error"],
  import_failed: ["فشل الاستيراد", "Import failed"], watch_failed: ["فشلت مراقبة المجلد", "Folder watching failed"],
};
const SIM = "__sim__";
let LANG = "ar";
const t = (k, v = {}) => {
  let s = (I18N[k] || [k, k])[LANG === "ar" ? 0 : 1];
  for (const [a, b] of Object.entries(v)) s = s.split(`{${a}}`).join(b);
  return s;
};
const $ = (s, el = document) => el.querySelector(s);
const $$ = (s, el = document) => [...el.querySelectorAll(s)];
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);
const V = $("#view");


// ---------------------------------------------------------------- state
const S = {
  tab: "files", psub: "print", pst: "work", showOld: false, settings: {}, files: [], inbox: [], ticked: [], current: null, anchor: null,
  src: "all",
  fview: (() => { try { return localStorage.getItem("copypro.fview") || "cards"; } catch (_) { return "cards"; } })(),
  jobsHidden: (() => { try { return !!localStorage.getItem("jobsHidden"); } catch (_) { return false; } })(),
  q: "", sort: "new", when: "all", logSrc: "all", printers: [], jobs: [], seq: 0, statusTick: 0,
  vsel: { fid: null, pages: new Set() }, lastSummary: null, calcMode: "auto", calc: {}, home: "", noPrinters: false, office: null,
  form: null,
};

async function api(name, ...args) {
  const r = await window.pywebview.api[name](...args);
  if (!r.ok) throw Object.assign(new Error(r.error), { code: r.error, detail: r.detail });
  return r.data;
}
function fail(e) {
  const known = I18N[e.code];
  toast((known ? t(e.code) : t("internal")) + (e.detail && !known ? `: ${e.detail}` : ""), "err");
}

// ---------------------------------------------------------------- formatting
const fmtNum = (n) => Number(n || 0).toLocaleString("en-US");
function fmtSize(b) {   // ⁦…⁩ keeps "1.4 MB" left-to-right inside Arabic text
  if (b < 1024) return `⁦${b} B⁩`;
  if (b < 1048576) return `⁦${(b / 1024).toFixed(0)} KB⁩`;
  return `⁦${(b / 1048576).toFixed(1)} MB⁩`;
}
const fmtTime = (ts) => new Date(ts * 1000).toLocaleString(LANG === "ar" ? "ar-u-nu-latn" : "en-GB",
  { day: "2-digit", month: "2-digit", hour: "2-digit", minute: "2-digit" });
// list column: time for today's files, date for older ones
const fmtShort = (ts) => new Date(ts * 1000).toLocaleString(LANG === "ar" ? "ar-u-nu-latn" : "en-GB",
  ts >= startOf("today") ? { hour: "2-digit", minute: "2-digit" } : { day: "2-digit", month: "2-digit" });
const fmtDur =(s) => (s >= 3600 ? `${Math.floor(s / 3600)}:${String(Math.floor((s % 3600) / 60)).padStart(2, "0")}h` : s >= 60 ? `${Math.round(s / 60)} min` : `${s} s`);
const srcLabel = (s) => t("src_" + s);
const printerLabel = (n) => (n === SIM ? t("sim_printer") : n);

// ---------------------------------------------------------------- toasts & modals
function toast(msg, kind = "", action = null, ms = 2500) {
  const el = document.createElement("div");
  el.className = `toast ${kind}`;
  el.innerHTML = `<span>${msg}</span>`;
  if (action) {
    const b = document.createElement("button");
    b.textContent = action.label;
    b.onclick = () => { el.remove(); action.fn(); };
    el.appendChild(b);
    ms = 5000;
  }
  ms = Math.min(ms, action ? 5000 : kind === "err" ? 4000 : 2500);   // short and quiet: errors and offers stay a little longer
  $("#toasts").appendChild(el);
  setTimeout(() => el.remove(), ms);
}
function modal(title, body, buttons, wide = false) {
  return new Promise((resolve) => {
    const bg = document.createElement("div");
    bg.className = "modal-bg";
    bg.innerHTML = `<div class="modal ${wide ? "wide" : ""}"><h3>${title}</h3><div class="mbody">${body}</div><div class="btn-row"></div></div>`;
    const row = $(".btn-row", bg);
    const done = (v) => { bg.remove(); document.removeEventListener("keydown", onKey); resolve(v); };
    for (const b of buttons) {
      const el = document.createElement("button");
      el.className = `btn ${b.cls || ""}`;
      el.textContent = b.label;
      el.onclick = () => done(b.value === undefined ? b.label : (typeof b.value === "function" ? b.value(bg) : b.value));
      row.appendChild(el);
    }
    const onKey = (e) => { if (e.key === "Escape") done(null); };
    document.addEventListener("keydown", onKey);
    bg.addEventListener("mousedown", (e) => { if (e.target === bg) done(null); });
    $("#modalRoot").appendChild(bg);
    const first = $("input", bg);
    if (first) { first.focus(); first.select?.(); }
  });
}
const confirmBox = (html, okLabel = t("confirm"), danger = true) =>
  modal(t("confirm"), `<p>${html}</p>`, [{ label: t("cancel"), value: false }, { label: okLabel, value: true, cls: danger ? "primary danger" : "primary" }]);

// ---------------------------------------------------------------- theme & language
// icons from Windows' own icon font (Segoe MDL2 Assets / Fluent Icons): nothing to download, works offline
const MI = { home: "E80F", folder: "E8B7", print: "E749", chart: "E9D2", upload: "E898", phone: "E8EA", settings: "E713",
  doc: "E8A5", page: "E7C3", check: "E73E", list: "EA37", grid: "F0E2", tiles: "ECA5", delete: "E74D", save: "E74E", idcard: "E779",
  copy: "E8C8", paste: "E77F", add: "E710", zoomin: "E8A3", zoomout: "E71F",
  view: "E890", send: "E724", chat: "E8BD", calc: "E8EF", brush: "E771", close: "E711", mail: "E715", pause: "E769", play: "E768", rename: "E8AC", more: "E712", rotate: "E7AD", undo: "E7A7", tools: "E90F", select: "E8B3", down: "E70D", history: "E81C",
  inbox: "E896", log: "E81C", import: "E8E5" };
// 3D icons: Microsoft Fluent Emoji 3D (MIT), stored in web/icons so they work offline.
// Small controls (arrows, close, more, view toggles) keep the font glyph: a 3D picture there is noise.
// Sidebar nav + top-level action icons stay flat monochrome glyphs (enterprise look); richer 3D icons remain inside content panels.
const MI3 = new Set(["home", "folder", "print", "chart", "upload", "doc", "page", "check", "delete", "save",
  "copy", "add", "zoomin", "zoomout", "view", "send", "chat", "calc", "brush", "mail", "pause", "play", "rename",
  "rotate", "undo", "tools", "history"]);
const mi = (name) => MI3.has(name) ? `<img class="mi mi3" src="icons/${name}.png" alt="" aria-hidden="true">`
  : `<span class="mi" aria-hidden="true">&#x${MI[name]};</span>`;
// a dropdown under a button: items are {icon, label, fn, danger, off} or "-" for a divider line
function popMenu(anchor, items) {
  $$(".pop").forEach((m) => m.remove());
  const menu = document.createElement("div");
  menu.className = "id-menu pop";
  menu.setAttribute("role", "menu");
  menu.innerHTML = items.map((it, i) => it === "-" ? `<hr>`
    : `<button role="menuitem" data-i="${i}" ${it.off ? "disabled" : ""} class="${it.danger ? "danger" : ""}">${it.icon ? mi(it.icon) : `<span class="mi"></span>`} ${it.label}</button>`).join("");
  document.body.appendChild(menu);
  const r = anchor.getBoundingClientRect(), rtl = document.documentElement.dir === "rtl";
  const x = rtl ? r.right - menu.offsetWidth : r.left;
  menu.style.left = `${Math.max(8, Math.min(x, innerWidth - menu.offsetWidth - 8))}px`;
  menu.style.top = `${r.bottom + 4 + menu.offsetHeight > innerHeight ? r.top - menu.offsetHeight - 4 : r.bottom + 4}px`;
  const close = () => { menu.remove(); document.removeEventListener("pointerdown", away, true); document.removeEventListener("keydown", esc1, true); };
  const away = (ev) => { if (!menu.contains(ev.target) && !anchor.contains(ev.target)) close(); };
  const esc1 = (ev) => { if (ev.key === "Escape") { close(); anchor.focus(); } };
  setTimeout(() => { document.addEventListener("pointerdown", away, true); document.addEventListener("keydown", esc1, true); });
  menu.onclick = (ev) => {
    const b = ev.target.closest("[data-i]");
    if (!b || b.disabled) return;
    close();
    items[+b.dataset.i].fn();
  };
  menu.querySelector("button:not(:disabled)")?.focus();
}
// a toolbar button that opens a dropdown: label + small ▾
const ddBtn = (id, icon, label, extra = "") => `<button class="btn sm" id="${id}" aria-haspopup="menu" ${extra}>${icon ? mi(icon) : ""} ${label} <span class="mi dd">&#xE70D;</span></button>`;
function applyTheme(mode) {
  try { localStorage.setItem("copypro.theme", mode); } catch (e) { /* private mode */ }
  const dark = mode === "dark" || (mode === "system" && matchMedia("(prefers-color-scheme: dark)").matches);
  document.documentElement.setAttribute("data-theme", mode === "glass" ? "glass" : dark ? "dark" : "light");
  $$("#themeSeg button").forEach((b) => b.classList.toggle("on", b.dataset.m === mode));
}
matchMedia("(prefers-color-scheme: dark)").addEventListener("change", () => applyTheme(S.settings.theme || "light"));

function applyLang() {
  document.documentElement.lang = LANG;
  document.documentElement.dir = LANG === "ar" ? "rtl" : "ltr";
  $("#tagline").textContent = S.settings.shop_name || t("tagline");
  const TAB_IC = { files: "inbox", mobile: "phone", ids: "idcard", print: "log" };
  $$("#tabs button").forEach((b) => (b.innerHTML = `<span class="ti">${mi(TAB_IC[b.dataset.tab])}</span>${t("tab_" + b.dataset.tab)}`));
  $("#dropBtn").innerHTML = `${mi("phone")} ${t("drop_btn")}`;
  $("#dropBtn").classList.toggle("live", !!S.settings.drop);
  $("#setBtn").innerHTML = `${mi("settings")} ${t("settings")}`;
  $("#addBtn").innerHTML = `${mi("import")} ${t("import")}`;
  $("#gq").placeholder = t("search");
  $("#dropText").textContent = t("drop_here");
  applyTheme(S.settings.theme || "light");
  updateSimBadge();
  drawStatus();   // the tab labels were just rewritten: put the Print tab's counter back
  drawNewCount();
  drawMobCount();
}
function updateSimBadge() {
  const on = S.noPrinters || S.settings.simulate;
  const b = $("#simBadge");
  b.classList.toggle("hidden", !on);
  b.textContent = t("simulated");
  b.title = t("simulated_hint");
}
async function saveSetting(changes, quiet = true) {
  try {
    S.settings = await api("save_settings", changes);
    if (!quiet) toast(t("settings_saved"), "ok", null, 2000);
  } catch (e) { fail(e); throw e; }
}

// ---------------------------------------------------------------- navigation
function go(tab) {
  if (tab === "viewer") tab = "files";   // the viewer lives inside the Files tab
  if (tab !== "print") idRestoreForm();   // the IDs sheet's true-size settings are not for the next customer
  S.tab = tab;

  $$("#tabs button").forEach((b) => b.classList.toggle("on", b.dataset.tab === tab));
  render();
}
function goPrint() { S.psub = "print"; go("print"); }
async function render() {
  try {
    if (S.tab === "files") { await loadFiles(); viewFiles(); }
    else if (S.tab === "mobile") { await loadFiles(); viewMobile(); }
    else if (S.tab === "ids") await viewIds();
    else await viewPrint();
  } catch (e) { fail(e); }
}
async function loadFiles() {
  S.files = await api("files");
  S.inbox = S.files.filter((f) => !f.area);         // «الوارد»: files with no home (not ids, not mobile)
  S.mobile = S.files.filter((f) => f.area === "mobile");   // «الموبايل»: everything that arrived from a phone
  const ids = new Set(S.inbox.map((f) => f.id));
  S.ticked = S.ticked.filter((i) => ids.has(i));
  if (!ids.has(S.current)) S.current = S.inbox[0]?.id ?? null;
  drawNewCount();
  drawMobCount();
}
// printed: null = not printed yet, 0 = from before 2.12 (unknown, shown as neither), else when
const isNew = (f) => f.printed == null;
// the Inbox tab's counter: files that came in and were not printed yet
function drawNewCount() {
  const tab = $('#tabs button[data-tab="files"]');
  if (!tab) return;
  tab.querySelector(".tab-count")?.remove();
  const n = S.inbox.filter(isNew).length;
  if (!n) return;
  const c = document.createElement("span");
  c.className = "tab-count new";
  c.textContent = fmtNum(n);
  c.title = t("new_n", { n });
  tab.appendChild(c);
}
// the Phone tab's counter: how many files from a phone are still waiting to be sorted
function drawMobCount() {
  const tab = $('#tabs button[data-tab="mobile"]');
  if (!tab) return;
  tab.querySelector(".tab-count")?.remove();
  const n = (S.mobile || []).length;
  if (!n) return;
  const c = document.createElement("span");
  c.className = "tab-count new";
  c.textContent = fmtNum(n);
  tab.appendChild(c);
}
const stepH = (n, key) => `<span class="step-n" aria-hidden="true">${n}</span>${t(key)}`;
// switching tabs reuses a list fetched in the last 15 s (asking Windows for printers each time was the slow part)
let printersAt = 0;
async function loadPrinters(force = false) {
  if (force || !S.printers.length || Date.now() - printersAt > 15000) { S.printers = await api("printers"); printersAt = Date.now(); }
  return S.printers;
}
const fileById = (id) => S.files.find((f) => f.id === id);
// file icon in the look of the type it was received as (Word/PowerPoint are stored as PDF; f.orig keeps the real name)
const FTYPES = [[/^(docx?|dotx?|docm|rtf|odt)$/, "W", "#185abd"], [/^(pptx?|ppsx?|odp)$/, "P", "#c43e1c"],
  [/^(xlsx?|xlsm|csv|ods)$/, "X", "#107c41"], [/^pdf$/, "PDF", "#e5252a"], [/^txt$/, "TXT", "#6b7280"]];
function fileIcon(f) {
  const ext = ((f.orig || f.name).split(".").pop() || "").toLowerCase();
  const [, lbl, c] = FTYPES.find(([re]) => re.test(ext)) || [0, f.kind === "pdf" ? "PDF" : "IMG", f.kind === "pdf" ? "#e5252a" : "#0f9d8a"];
  return `<svg class="fi" viewBox="0 0 26 32" aria-hidden="true"><path d="M3 1h14l8 8v20a2 2 0 0 1-2 2H3a2 2 0 0 1-2-2V3a2 2 0 0 1 2-2z" fill="#fff" stroke="#d9d6e8"/>
    <path d="M17 1v6a2 2 0 0 0 2 2h6" fill="#eceaf5" stroke="#d9d6e8"/><rect y="16" width="20" height="11" rx="2" fill="${c}"/>
    <text x="10" y="24.2" font-size="${lbl.length > 1 ? 6.5 : 8}" font-weight="700" fill="#fff" text-anchor="middle" font-family="Segoe UI,Arial">${lbl}</text></svg>`;
}

// ================================================================ TAB: IDs on A4 («الهويات»)
// Phone photos of ID cards -> cut out and straightened in Python (core/idcards.py) -> placed at true size on A4.
// The template fills itself; dragging a card on the preview is an optional override.
const ID_KINDS = ["unified", "passport", "residence", "ration"];
const FORM0 = { what: "current", printer: null, paper: "A4", orientation: "auto", color: false, duplex: "none",
  range: "all", range_text: "", copies: 1, collate: true, scale: "auto", separator: false };
S.ids = { kind: "unified", gray: false, cards: [], pages: null, moved: false, split: false, clip: null, ghost: [] };
const idSides = (kind) => S.settings.id_sizes[kind][2];
const idOpt = (v, label, sel) => `<option value="${v}" ${sel === v ? "selected" : ""}>${label}</option>`;

async function viewIds() {
  await loadFiles();
  const I = S.ids;
  const imgs = S.files.filter((f) => f.area === "ids" && f.kind === "image").slice(0, 40);
  const has = I.cards.length > 0;
  V.innerHTML = `
  <section class="card ids-top">
    <label class="field"><span>${t("id_kind")}</span><select id="idKind">${ID_KINDS.map((k) => idOpt(k, t("idk_" + k), I.kind)).join("")}</select></label>
    <button class="btn" id="idImport">${mi("upload")} ${t("id_import")}</button>
    <button class="btn" id="idSizes">${t("id_sizes")}</button>
    <label class="chk"><input type="checkbox" id="idGray" ${I.gray ? "checked" : ""}> ${t("id_gray")}</label>
    <label class="field"><span>${t("id_front_at")}</span><select id="idFront">${idOpt("right", t("id_right"), S.settings.id_front)}${idOpt("left", t("id_left"), S.settings.id_front)}</select></label>
    <label class="chk"><input type="checkbox" id="idCut" ${S.settings.id_cut_lines ? "checked" : ""}> ${t("id_cut")}</label>
    <label class="chk" title="${t("id_split_print")}"><input type="checkbox" id="idSplit" ${I.split ? "checked" : ""}> ${t("id_split")}</label>
    <span class="grow"></span>
    <button class="btn" id="idClear" ${has ? "" : "disabled"}>${t("id_clear")}</button>
    <button class="btn" id="idPdf" ${has ? "" : "disabled"}>PDF</button>
    <button class="btn" id="idJpg" ${has ? "" : "disabled"} title="${t("id_jpg_hint")}">JPG</button>
    <button class="btn primary" id="idPrint" ${has ? "" : "disabled"}>${mi("print")} ${t("print")}</button>
  </section>
  <div class="ids-grid">
    <section class="card"><h3 class="step-h">${stepH(1, "id_step_add")}</h3><p class="dim">${t("id_photos_hint")}</p>
      <div class="id-pick">${imgs.map((f) => `<div class="id-ph-w"><button class="id-ph" data-fid="${f.id}" title="${esc(f.name)}"><img data-thumb="${f.id}" alt=""><small>${esc(f.name)}</small></button>
          <button class="id-ph-del" data-del="${f.id}" title="${t("delete")}" aria-label="${t("delete")}">${mi("delete")}</button></div>`).join("")
        || `<div class="empty">${t("id_no_photos")}</div>`}</div></section>
    <section class="card"><h3 class="step-h">${stepH(2, "id_step_crop")}</h3><div id="idRows"></div></section>
    <section class="card"><div class="row"><h3 class="grow step-h">${stepH(3, "id_step_sheet")}</h3>
      <button class="btn sm" id="idAddPage" ${has ? "" : "disabled"}>${mi("add")} ${t("id_add_page")}</button>
      <button class="btn sm" id="idReset" ${I.moved ? "" : "disabled"}>${t("id_reset")}</button></div>
      <div id="idPages" class="id-pages"></div></section>
  </div>`;
  for (const img of $$("[data-thumb]")) api("page_img", +img.dataset.thumb, 0, 160).then((u) => (img.src = u)).catch(() => {});
  $("#idKind").onchange = (e) => (I.kind = e.target.value);
  $("#idGray").onchange = (e) => (I.gray = e.target.checked);
  // saved settings, so the shop's choice stays for the next customer
  $("#idFront").onchange = async (e) => {
    try { S.settings = await api("save_settings", { id_front: e.target.value }); } catch (err) { return fail(err); }
    I.pages = null; I.moved = false;
    if ($("#idReset")) $("#idReset").disabled = true;
    idDrawPages().catch(fail);
  };
  $("#idCut").onchange = async (e) => {
    try { S.settings = await api("save_settings", { id_cut_lines: e.target.checked }); } catch (err) { fail(err); }
  };
  $("#idSplit").onchange = (e) => { I.split = e.target.checked; idChanged().catch(fail); };
  $("#idAddPage").onclick = async () => {
    if (!I.pages) I.pages = await idLayout();
    I.pages.push([]);
    idEdited();
  };
  $("#idImport").onclick = async () => {   // its own import: pictures only, no «مكرر» questions
    try { await afterImport(await api("id_import_dialog"), () => {}); } catch (e) { fail(e); }
  };
  $("#idSizes").onclick = idSizesEditor;
  $("#idClear").onclick = () => { Object.assign(I, { cards: [], pages: null, moved: false }); viewIds(); };
  $("#idReset").onclick = () => { I.pages = null; I.moved = false; $("#idReset").disabled = true; idDrawPages().catch(fail); };
  $("#idJpg").onclick = (e) => idBusy(e.target, async () => {
    const list = await idMakePdf("jpg");
    // straight to «حفظ باسم»: the picture goes to the phone or a folder the customer takes
    toast(t("id_jpg_ok", { n: list.length }), "ok", { label: t("save_as"), fn: () => api("save_as", list.map((f) => f.id)).catch(fail) });
  });
  $("#idPdf").onclick = (e) => idBusy(e.target, async () => {
    const f = await idMakePdf();
    toast(t("id_pdf_ok"), "ok", { label: t("view"), fn: () => { S.current = f.id; go("viewer"); } });
  });
  $("#idPrint").onclick = (e) => idBusy(e.target, async () => {
    const f = await idMakePdf();
    await loadFiles();
    S.current = f.id;
    // true size: an 86 mm card must come out 86 mm, never shrunk to the printer's printable area.
    // Only for this sheet: idRestoreForm() puts scale/colour back once it is printed or the owner leaves the tab.
    const prev = S.form || FORM0;
    S.idsPrev = S.idsPrev || { scale: prev.scale, color: prev.color };
    S.idsPrev = { ...S.idsPrev, duplex: S.idsPrev.duplex ?? prev.duplex };
    // backs on their own sheet only line up when the sheet is printed on both sides, flipped on the long edge
    S.form = { ...prev, what: "current", paper: "A4", scale: "actual", color: !I.gray, duplex: I.split ? "long" : "none", range: "all", range_text: "" };
    goPrint();
  });
  $$(".id-ph").forEach((b) => (b.onclick = () => { idQ = idQ.then(() => idBusy(b, () => idAdd(+b.dataset.fid))); }));
  // same delete as the Files tab (store.delete_files); cards already cut from the photo keep working
  $$(".id-ph-del").forEach((b) => (b.onclick = async () => {
    if (!(await confirmBox(t("sel_delete_q", { n: 1 }), t("delete")))) return;
    try { await api("delete_files", [+b.dataset.del]); viewIds(); } catch (e) { fail(e); }
  }));
  idDrawRows();
  const cols = $$(".ids-grid > section");
  resizable(cols[0], { prop: "--w-ids-ph", edge: "end", min: 200, max: 480, keep: () => cols[1] });
  resizable(cols[2], { prop: "--w-ids-sh", edge: "start", min: 280, max: 640, keep: () => cols[1] });
  await idDrawPages();
}
function idRestoreForm() {
  if (S.idsPrev && S.form) Object.assign(S.form, S.idsPrev);
  S.idsPrev = null;
}
let idQ = Promise.resolve();   // photos are added one at a time, in click order (pywebview runs calls in parallel)
async function idBusy(btn, fn) {
  btn.disabled = true;
  btn.classList.add("busy");
  try { await fn(); } catch (e) { fail(e); } finally { btn.disabled = false; btn.classList.remove("busy"); }
}
function idChanged() {
  const I = S.ids;
  I.pages = null; I.moved = false;
  ["#idClear", "#idPdf", "#idJpg", "#idPrint", "#idAddPage"].forEach((s) => { if ($(s)) $(s).disabled = !I.cards.length; });
  if ($("#idReset")) $("#idReset").disabled = true;
  idDrawRows();
  return idDrawPages();
}
async function idAdd(fid) {
  const I = S.ids, kind = I.kind;
  // the national card has measured reference colours (idcards.REF_PAPER): it starts in «ألوان الأصل»
  const info = await api("id_card", fid, kind, null, false, kind === "unified" ? "original" : "light");
  info.warn = !info.auto;
  const last = I.cards[I.cards.length - 1];
  // upload order: front, back, front, back… («تبديل» fixes a row that came the other way round)
  let ci = I.cards.length, side = "front";
  if (idSides(kind) === 2 && last && last.kind === kind && last.front && !last.back && !last.noBack) {
    ci--; side = "back"; last.back = info;
    // the side where the face model sees the holder's photo is the front, whatever the click order
    if (info.face > .75 && (last.front.face ?? 0) < .5) { [last.front, last.back] = [info, last.front]; side = "front"; }
  } else I.cards.push({ kind, front: info, back: null, noBack: idSides(kind) === 1, copies: 1 });
  await idChanged();
  if (info.warn) await idCorners(ci, side);   // the card was not found: let the owner set the corners now
}
async function idRedo(ci, side, patch = {}) {
  const c = S.ids.cards[ci], info = c[side];
  if (!info) return;
  const n = await api("id_card", info.fid, c.kind, patch.corners || info.corners, patch.turn ?? info.turn ?? 0,
    patch.enhance || info.enhance, patch.tone || info.tone, patch.trim ?? info.trim);
  n.warn = patch.corners ? false : info.warn;
  c[side] = n;
}
function idCell(ci, side) {
  const c = S.ids.cards[ci], info = c[side];
  if (side === "back" && (c.noBack || idSides(c.kind) === 1)) return `<div class="id-cell none">${t("id_no_back")}</div>`;
  if (!info) return `<div class="id-cell none">${t("id_wait_back")}</div>`;
  const b = (act, label, on = false, name = "") => `<button class="btn sm ${on ? "on" : ""}" data-act="${act}" data-i="${ci}" data-side="${side}"
    ${name ? `aria-label="${name}" title="${name}"` : ""}>${label}</button>`;
  return `<div class="id-cell"><img src="${info.thumb}" alt="">${info.warn ? `<span class="badge warn">${t("id_check_crop")}</span>` : ""}
    ${idIssues(info)}
    <div class="id-acts">${b("crop", t("id_crop"))}${b("cmp", t("id_cmp"))}
      <span class="id-rot" role="group" aria-label="${t("id_rotate")}">${b("rotl", "↺ 90°", false, t("id_rot_left"))}${b("flip", "180°", false, t("id_flip"))}${b("rotr", "↻ 90°", false, t("id_rot_right"))}</span>${b("orig", t("id_orig"), info.enhance === "original")}${b("shadow", t("id_shadow"), info.enhance === "shadow")}${b("tune", t("id_tune"), info.trim > 0 || info.tone.some((v) => v !== 100))}</div></div>`;
}
// photo problems found in Python (idcards.quality), worst first; a clean photo says so
function idIssues(info) {
  const list = info.issues || [];
  if (!list.length) return `<div class="id-q"><span class="q ok">✓ ${t("q_ok")}</span></div>`;
  return `<div class="id-q">${list.map((q) => `<span class="q ${q.level}">⚠ ${t(q.code, { dpi: q.dpi })}</span>`).join("")}</div>`;
}
// the photo as it came in next to the card as it will print
function idCompare(ci, side) {
  const info = S.ids.cards[ci][side];
  return modal(t("id_cmp"), `<div class="id-cmp"><figure><img src="${info.src}" alt=""><figcaption>${t("id_cmp_before")}</figcaption></figure>
    <figure><img src="${info.thumb}" alt=""><figcaption>${t("id_cmp_after")}</figcaption></figure></div>`,
  [{ label: t("close"), value: null }], true);
}
function idDrawRows() {
  const box = $("#idRows");
  if (!box) return;
  const I = S.ids;
  box.innerHTML = I.cards.length ? I.cards.map((c, i) => `
    <div class="id-row">
      <div class="id-row-head"><b>${i + 1}</b>
        <select data-kind="${i}">${ID_KINDS.map((k) => idOpt(k, t("idk_" + k), c.kind)).join("")}</select>
        <label class="id-copies" title="${t("id_copies")}">× <input type="number" min="1" max="20" value="${c.copies || 1}" data-copies="${i}"></label>
        <span class="grow"></span>
        ${idSides(c.kind) === 2 ? `<button class="btn sm" data-act="swap" data-i="${i}">${t("id_swap")}</button>
        <button class="btn sm ${c.noBack ? "on" : ""}" data-act="noback" data-i="${i}">${t("id_no_back")}</button>` : ""}
        <button class="btn sm danger" data-act="del" data-i="${i}" title="${t("delete")}">${mi("delete")}</button></div>
      <div class="id-sides"><div><small class="dim">${t("id_front")}</small>${idCell(i, "front")}</div>
        <div><small class="dim">${t("id_back")}</small>${idCell(i, "back")}</div></div>
    </div>`).join("") : `<div class="empty">${t("id_empty")}</div>`;
  $$("[data-act]", box).forEach((el) => (el.onclick = () => idBusy(el, async () => {
    const i = +el.dataset.i, side = el.dataset.side, c = I.cards[i], act = el.dataset.act;
    if (act === "crop") return idCorners(i, side);
    if (act === "cmp") return idCompare(i, side);
    if (act === "tune") return idTune(i, side);
    if (act === "swap") [c.front, c.back] = [c.back, c.front];
    else if (act === "noback") c.noBack = !c.noBack;
    else if (act === "del") I.cards.splice(i, 1);
    // each side turns on its own: ↻ +90, ↺ -90, 180 (clockwise degrees, kept 0/90/180/270)
    else if (act === "flip" || act === "rotl" || act === "rotr")
      await idRedo(i, side, { turn: ((c[side].turn || 0) + { flip: 180, rotl: 270, rotr: 90 }[act]) % 360 });
    else if (act === "shadow") await idRedo(i, side, { enhance: c[side].enhance === "shadow" ? "light" : "shadow" });
    else if (act === "orig") await idRedo(i, side, { enhance: c[side].enhance === "original" ? "light" : "original" });
    await idChanged();
  })));
  $$("[data-copies]", box).forEach((el) => (el.onchange = () => {
    I.cards[+el.dataset.copies].copies = Math.min(20, Math.max(1, Math.round(+el.value) || 1));
    idChanged().catch(fail);
  }));
  $$("[data-kind]", box).forEach((el) => (el.onchange = async () => {
    const i = +el.dataset.kind, c = I.cards[i];
    c.kind = el.value;
    if (idSides(c.kind) === 1) c.noBack = true;
    try { for (const side of ["front", "back"]) await idRedo(i, side); } catch (e) { fail(e); }   // re-cut at this kind's size
    await idChanged();
  }));
}
const idPayload = () => S.ids.cards.map((c) => ({ kind: c.kind, front: c.front?.path || null, back: c.noBack ? null : c.back?.path || null,
  turn: { front: c.front?.turn || 0, back: c.back?.turn || 0 } }));   // an upright side (90/270) gets an upright slot
// the template, with each card repeated «× copies» times; slots point back at the real card
async function idLayout() {
  const I = S.ids, idx = I.cards.flatMap((c, i) => Array(c.copies || 1).fill(i)), one = idPayload();
  const pages = await api("id_layout", idx.map((i) => one[i]), I.split);
  return pages.map((pg) => pg.map((s) => ({ ...s, card: idx[s.card] })));
}
async function idDrawPages() {
  const box = $("#idPages");
  if (!box) return;
  const I = S.ids;
  if (!I.cards.length) { box.innerHTML = `<div class="empty">${t("id_empty")}</div>`; return; }
  if (!I.pages) {
    I.pages = await idLayout();
    I.ghost = (I.pages[0] || []).map(({ x, y, w, h }) => ({ x, y, w, h }));   // the template, drawn faintly behind every sheet
  }
  const pct = (v, of) => `${(v / of) * 100}%`;
  const at = (s) => `left:${pct(s.x, 210)};top:${pct(s.y, 297)};width:${pct(s.w, 210)};height:${pct(s.h, 297)}`;
  box.innerHTML = I.pages.map((pg, pi) => `<div class="id-page" data-p="${pi}">${I.ghost.map((g) => `<i class="id-ghost" style="${at(g)}"></i>`).join("")}${pg.map((s, si) => {
    const c = I.cards[s.card], info = c && c[s.side];
    return info ? `<img class="id-slot" data-p="${pi}" data-s="${si}" src="${info.thumb}" draggable="false" alt="" style="${at(s)}">` : "";
  }).join("")}</div>`).join("") + `<small class="dim">${t("id_pages", { n: I.pages.length })} · ${t("id_drag_hint")}</small>`;
  $$(".id-slot", box).forEach(idDraggable);
  // a click on an empty spot of a sheet: paste there, or delete an empty sheet
  $$(".id-page", box).forEach((pg) => (pg.onclick = (e) => {
    if (e.target !== pg && !e.target.classList.contains("id-ghost")) return;
    const r = pg.getBoundingClientRect(), k = 210 / r.width;
    idMenu(e, +pg.dataset.p, null, { x: (e.clientX - r.left) * k, y: (e.clientY - r.top) * k });
  }));
}
// after any hand edit of the sheets: keep it (until «إعادة الترتيب») and redraw
function idEdited() {
  S.ids.moved = true;
  if ($("#idReset")) $("#idReset").disabled = false;
  idDrawPages().catch(fail);
}
const ID_STEP = 1.05;   // «تكبير/تصغير»: 5 % a click, the card keeps its shape
function idFit(s) {   // keep a card inside the sheet's margins, in whole mm
  const m = S.settings.id_spacing.margin, clamp = (v, lo, hi) => Math.min(hi, Math.max(lo, v));
  s.w = clamp(s.w, 10, 210 - 2 * m); s.h = clamp(s.h, 10, 297 - 2 * m);
  s.x = clamp(Math.round(s.x), m, 210 - m - s.w); s.y = clamp(Math.round(s.y), m, 297 - m - s.h);
  return s;
}
function idMenu(e, pi, si, spot) {
  $$(".id-menu").forEach((m) => m.remove());
  const I = S.ids, page = I.pages[pi], s = si == null ? null : page[si];
  const item = (act, icon, label, off = false) => `<button data-m="${act}" ${off ? "disabled" : ""}>${mi(icon)} ${label}</button>`;
  const menu = document.createElement("div");
  menu.className = "id-menu";
  menu.innerHTML = s
    ? item("copy", "copy", t("id_copy")) + item("paste", "paste", t("id_paste"), !I.clip)
      + item("bigger", "zoomin", t("id_bigger")) + item("smaller", "zoomout", t("id_smaller"))
      + `<div class="id-move"><small>${t("id_move")}</small><span>${[["up", "↑"], ["left", "←"], ["down", "↓"], ["right", "→"]]
        .map(([d, a]) => `<button data-m="${d}">${a}</button>`).join("")}</span></div>`
      + `<div class="id-move"><small>${t("id_to_page")}</small><span>${I.pages.map((_, n) => n === pi ? ""
        : `<button data-m="to" data-to="${n}">${n + 1}</button>`).join("")}<button data-m="to" data-to="new" title="${t("id_add_page")}">+</button></span></div>`
      + item("del", "delete", t("delete"))
    : item("paste", "paste", t("id_paste"), !I.clip) + item("delpage", "delete", t("id_del_page"), page.length > 0 || I.pages.length < 2);
  document.body.appendChild(menu);
  const mw = menu.offsetWidth, mh = menu.offsetHeight;
  menu.style.left = `${Math.min(e.clientX, innerWidth - mw - 8)}px`;
  menu.style.top = `${Math.min(e.clientY, innerHeight - mh - 8)}px`;
  const close = () => { menu.remove(); document.removeEventListener("pointerdown", away, true); };
  const away = (ev) => { if (!menu.contains(ev.target)) close(); };
  setTimeout(() => document.addEventListener("pointerdown", away, true));
  menu.onclick = (ev) => {
    const b = ev.target.closest("[data-m]");
    if (!b) return;
    const act = b.dataset.m, nudge = { up: [0, -1], down: [0, 1], left: [-1, 0], right: [1, 0] }[act];
    if (nudge) { s.x += nudge[0]; s.y += nudge[1]; idFit(s); idEdited(); return; }   // menu stays open for more steps
    if (act === "copy") I.clip = { ...s };
    else if (act === "paste") {
      const p = spot ? { x: spot.x - I.clip.w / 2, y: spot.y - I.clip.h / 2 } : { x: s.x + 5, y: s.y + 5 };
      page.push(idFit({ ...I.clip, ...p }));
    } else if (act === "bigger" || act === "smaller") {
      const f = act === "bigger" ? ID_STEP : 1 / ID_STEP, cx = s.x + s.w / 2, cy = s.y + s.h / 2;
      s.w = Math.round(s.w * f * 10) / 10; s.h = Math.round(s.h * f * 10) / 10;
      s.x = cx - s.w / 2; s.y = cy - s.h / 2;
      idFit(s);
    } else if (act === "to") {   // same place on the other sheet (a new one at the end for «+»)
      if (b.dataset.to === "new") I.pages.push([]);
      I.pages[b.dataset.to === "new" ? I.pages.length - 1 : +b.dataset.to].push(...page.splice(si, 1));
    } else if (act === "del") page.splice(si, 1);
    else if (act === "delpage") I.pages.splice(pi, 1);
    close();
    if (act !== "copy") idEdited();
  };
}
function idDraggable(img) {
  img.onpointerdown = (e) => {
    const s = S.ids.pages[+img.dataset.p][+img.dataset.s];
    const k = 210 / img.parentElement.getBoundingClientRect().width;   // mm per screen pixel
    const x0 = s.x, y0 = s.y, cx = e.clientX, cy = e.clientY;
    const clamp = (v, lo, hi) => Math.min(hi, Math.max(lo, v));
    const margin = S.settings.id_spacing.margin;
    img.setPointerCapture(e.pointerId);
    img.classList.add("drag");
    img.onpointermove = (m) => {
      s.x = clamp(Math.round(x0 + (m.clientX - cx) * k), margin, 210 - margin - s.w);   // 1 mm steps, inside the margin
      s.y = clamp(Math.round(y0 + (m.clientY - cy) * k), margin, 297 - margin - s.h);
      img.style.left = `${(s.x / 210) * 100}%`;
      img.style.top = `${(s.y / 297) * 100}%`;
    };
    img.onpointerup = (u) => {
      img.onpointermove = img.onpointerup = null;
      img.classList.remove("drag");
      if (s.x !== x0 || s.y !== y0) { S.ids.moved = true; if ($("#idReset")) $("#idReset").disabled = false; }
      else idMenu(u, +img.dataset.p, +img.dataset.s);   // a click, not a drag: the card's menu
    };
  };
}
async function idMakePdf(fmt = "pdf") {
  const I = S.ids;
  if (!I.pages) I.pages = await idLayout();
  const images = Object.fromEntries(I.cards.map((c, i) => [i, { front: c.front?.path || null, back: c.noBack ? null : c.back?.path || null }]));
  return api(fmt === "jpg" ? "id_jpg" : "id_pdf", I.pages.filter((pg) => pg.length), images, I.gray);   // an added sheet left empty is not printed
}
const LOUPE = 3;   // the loupe shows the corner under the finger this many times bigger
async function idCorners(ci, side) {
  const info = S.ids.cards[ci][side], k = info.src_scale;
  let pts = info.corners.map(([x, y]) => [x * k, y * k]);   // in the preview image's pixels
  const done = modal(t("id_crop"), `<div class="id-crop"><img src="${info.src}" alt="" draggable="false">
    <svg preserveAspectRatio="none"><polygon></polygon></svg>${pts.map((_, i) => `<i data-h="${i}"></i>`).join("")}
    <div class="id-loupe" hidden></div></div>
    <div class="row id-crop-tools"><button class="btn sm" data-ed="auto">${t("id_auto")}</button>
      <button class="btn sm" data-ed="snap">${t("id_snap")}</button><span class="grow dim" data-ed="msg"></span></div>
    <p class="dim">${t("id_crop_hint")}</p>`,
  [{ label: t("cancel"), value: null }, { label: t("save"), value: () => pts.map(([x, y]) => [x / k, y / k]), cls: "primary" }], true);
  const box = $$("#modalRoot .id-crop").pop(), img = $("img", box), svg = $("svg", box), loupe = $(".id-loupe", box);
  const tools = box.nextElementSibling, msg = $('[data-ed="msg"]', tools);
  const draw = () => {
    const W = img.naturalWidth || 1, H = img.naturalHeight || 1;
    svg.setAttribute("viewBox", `0 0 ${W} ${H}`);
    $("polygon", svg).setAttribute("points", pts.map((p) => p.join(",")).join(" "));
    $$("[data-h]", box).forEach((h, i) => { h.style.left = `${(pts[i][0] / W) * 100}%`; h.style.top = `${(pts[i][1] / H) * 100}%`; });
  };
  // magnified view of the dragged corner, in the image corner away from it so the finger never covers it
  const showLoupe = (p) => {
    const r = img.getBoundingClientRect(), W = img.naturalWidth || 1, H = img.naturalHeight || 1;
    const sx = r.width / W, sy = r.height / H, size = loupe.offsetWidth || 130;
    loupe.hidden = false;
    loupe.style.backgroundImage = `url("${info.src}")`;
    loupe.style.backgroundSize = `${r.width * LOUPE}px ${r.height * LOUPE}px`;
    loupe.style.backgroundPosition = `${size / 2 - p[0] * sx * LOUPE}px ${size / 2 - p[1] * sy * LOUPE}px`;
    const left = p[0] * sx < r.width / 2;
    loupe.style.left = left ? "" : "8px";
    loupe.style.right = left ? "8px" : "";
  };
  if (img.complete) draw(); else img.onload = draw;
  $$("[data-h]", box).forEach((h) => (h.onpointerdown = (e) => {
    h.setPointerCapture(e.pointerId);
    showLoupe(pts[+h.dataset.h]);
    h.onpointermove = (m) => {
      const r = img.getBoundingClientRect();
      pts[+h.dataset.h] = [Math.min(r.width, Math.max(0, m.clientX - r.left)) * (img.naturalWidth / r.width),
        Math.min(r.height, Math.max(0, m.clientY - r.top)) * (img.naturalHeight / r.height)];
      showLoupe(pts[+h.dataset.h]);
      draw();
    };
    h.onpointerup = () => { h.onpointermove = h.onpointerup = null; loupe.hidden = true; };
  }));
  // «كشف تلقائي» finds the card again; «ضبط دقيق» snaps the current corners onto the real edges (Python, full photo)
  $$("[data-ed]", tools).forEach((b) => b.tagName === "BUTTON" && (b.onclick = () => idBusy(b, async () => {
    const auto = b.dataset.ed === "auto";
    const r = await api("id_corners", info.fid, auto ? null : pts.map(([x, y]) => [x / k, y / k]));
    pts = r.corners.map(([x, y]) => [x * k, y * k]);
    msg.textContent = auto ? t(r.found ? (r.sure ? "id_auto_ok" : "id_auto_check") : "id_auto_none") : t("id_snap_ok");
    draw();
  })));
  const corners = await done;
  if (!corners) return;
  try { await idRedo(ci, side, { corners }); } catch (e) { return fail(e); }
  await idChanged();
}
// brightness / contrast / colour (20–200 %) and edge trim (0–10 mm) for one side; re-cut in Python on save
async function idTune(ci, side) {
  const info = S.ids.cards[ci][side];
  const names = ["id_bright", "id_contrast", "id_color"];
  const slider = (i) => `<label class="field"><span>${t(names[i])} <b data-v="${i}">${info.tone[i]}%</b></span>
    <input type="range" min="20" max="200" step="5" data-tone="${i}" value="${info.tone[i]}"></label>`;
  const done = modal(t("id_tune"), `<img class="id-tune-img" src="${info.thumb}" alt="">${[0, 1, 2].map(slider).join("")}
    <label class="field"><span>${t("id_trim")} <b data-v="trim">${info.trim} ${t("mm")}</b></span>
    <input type="range" min="0" max="10" step="0.5" data-trim value="${info.trim}"></label>
    <p class="dim">${t("id_trim_hint")}</p>`,
  [{ label: t("cancel"), value: null },
    { label: t("id_reset"), value: () => ({ tone: [100, 100, 100], trim: 0 }) },
    { label: t("save"), value: (bg) => ({ tone: [0, 1, 2].map((i) => +$(`[data-tone="${i}"]`, bg).value), trim: +$("[data-trim]", bg).value }), cls: "primary" }]);
  const box = $$("#modalRoot .modal").pop() || document;
  // live preview with CSS filters on the thumbnail; the real result is made in Python
  const img = $(".id-tune-img", box), ins = [0, 1, 2].map((i) => $(`[data-tone="${i}"]`, box)), tr = $("[data-trim]", box);
  const show = () => {
    ins.forEach((el, i) => ($(`[data-v="${i}"]`, box).textContent = `${el.value}%`));
    $('[data-v="trim"]', box).textContent = `${tr.value} ${t("mm")}`;
    img.style.filter = `brightness(${ins[0].value}%) contrast(${ins[1].value}%) saturate(${ins[2].value}%)`;
  };
  [...ins, tr].forEach((el) => (el.oninput = show));
  const v = await done;
  if (!v) return;
  try { await idRedo(ci, side, v); } catch (e) { return fail(e); }
  await idChanged();
}
async function idSizesEditor() {
  const sz = S.settings.id_sizes;
  const row = (k) => `<div class="row id-size"><span class="grow">${t("idk_" + k)}</span>
    <input type="number" min="20" max="200" step="0.5" data-w="${k}" value="${sz[k][0]}"> ×
    <input type="number" min="20" max="200" step="0.5" data-h="${k}" value="${sz[k][1]}"> ${t("mm")}</div>`;
  const sp = S.settings.id_spacing;
  const spRow = (k) => `<div class="row id-size"><span class="grow">${t("id_" + k)}</span>
    <input type="number" min="0" max="30" step="0.5" data-sp="${k}" value="${sp[k]}"> ${t("mm")}</div>`;
  // 0 is a valid spacing: only an empty or non-number field falls back to the saved value
  const num = (el, old) => (el.value === "" || isNaN(+el.value) ? old : Math.min(30, Math.max(0, +el.value)));
  const read = (bg) => ({
    sizes: Object.fromEntries(ID_KINDS.map((k) => [k, [+$(`[data-w="${k}"]`, bg).value || sz[k][0], +$(`[data-h="${k}"]`, bg).value || sz[k][1], sz[k][2]]])),
    spacing: { margin: num($('[data-sp="margin"]', bg), sp.margin), gap: num($('[data-sp="gap"]', bg), sp.gap) },
  });
  const r = await modal(t("id_sizes"), `<p class="dim">${t("id_sizes_hint")}</p>${ID_KINDS.map(row).join("")}
    <h4>${t("id_spacing")}</h4>${spRow("margin")}${spRow("gap")}`,
    [{ label: t("cancel"), value: null }, { label: t("save"), value: read, cls: "primary" }]);
  if (!r) return;
  const v = r.sizes;
  for (const k of ID_KINDS) if (v[k][0] < v[k][1]) v[k] = [v[k][1], v[k][0], v[k][2]];   // cards are kept landscape
  try {
    S.settings = await api("save_settings", { id_sizes: v, id_spacing: r.spacing });
    for (let i = 0; i < S.ids.cards.length; i++) for (const side of ["front", "back"]) await idRedo(i, side);   // re-cut at the new size
  } catch (e) { return fail(e); }
  S.ids.pages = null; S.ids.moved = false;
  viewIds();
}

// ================================================================ «استقبال من الموبايل»: customers send files by QR
function ding() {   // short two-tone chime, no sound file needed
  try {
    const ac = new AudioContext();
    [[880, 0], [1320, 0.16]].forEach(([f, at]) => {
      const o = ac.createOscillator(), g = ac.createGain();
      o.frequency.value = f; o.connect(g); g.connect(ac.destination);
      g.gain.setValueAtTime(0.0001, ac.currentTime + at);
      g.gain.exponentialRampToValueAtTime(0.25, ac.currentTime + at + 0.02);
      g.gain.exponentialRampToValueAtTime(0.0001, ac.currentTime + at + 0.3);
      o.start(ac.currentTime + at); o.stop(ac.currentTime + at + 0.32);
    });
    setTimeout(() => ac.close(), 800);
  } catch (_) { /* no audio device */ }
}
async function openDrop() {
  const bg = document.createElement("div");
  bg.className = "modal-bg";
  bg.innerHTML = `<div class="modal"><div class="row"><h3 class="grow" style="margin:0">${mi("phone")} ${t("drop_t")}</h3><button class="icon-btn" data-x>✕</button></div><div id="dropBody"></div></div>`;
  $("#modalRoot").appendChild(bg);
  const close = () => { bg.remove(); document.removeEventListener("keydown", key); };
  const key = (e) => { if (e.key === "Escape") close(); };
  document.addEventListener("keydown", key);
  $("[data-x]", bg).onclick = close;
  bg.addEventListener("mousedown", (e) => { if (e.target === bg) close(); });
  const draw = async () => {
    const body = $("#dropBody", bg);
    let d;
    try { d = await api("drop_info"); } catch (e) { return fail(e); }
    const sw = (id, on, label, desc) => `<label class="check"><span class="switch"><input type="checkbox" id="${id}" ${on ? "checked" : ""}><span></span></span><b>${t(label)}</b></label><p class="hint">${t(desc)}</p>`;
    body.innerHTML = sw("dOn", d.on, "drop_on", "drop_on_d") + sw("dDaily", d.daily, "drop_daily", "drop_daily_d")
      + (d.on ? (d.urls.length ? (d.qr ? `<div class="drop-qr"><img src="${d.qr}" alt="QR"></div>` : `<p class="note">${t(d.qr_error || "qr_missing")}</p>`)
          + `<div class="row"><code class="ltr grow mob-url">${esc(d.name_url)}</code><button class="btn sm" data-copy>${t("copy")}</button></div>`
          : `<p class="note">${t("mob_no_net")}</p>`)
        + `<div class="btn-row" style="margin-top:12px"><button class="btn primary" id="dPoster" ${d.qr ? "" : "disabled"}>${mi("print")} ${t("drop_poster")}</button>
          <button class="btn ghost" id="dNew">↻ ${t("drop_new")}</button></div>
          <p class="hint">${t("drop_hint")}</p>` : "");
    const save = async (k, v) => {
      try { await saveSetting({ [k]: v }, false); } catch (_) { /* redraw shows the real state */ }
      $("#dropBtn").classList.toggle("live", !!S.settings.drop);
      draw();
    };
    $("#dOn", body).onchange = (e) => save("drop", e.target.checked);
    $("#dDaily", body).onchange = (e) => save("drop_daily", e.target.checked);
    $("[data-copy]", body)?.addEventListener("click", () => api("copy_text", d.name_url).then(() => toast(t("copied"), "ok")).catch(fail));
    $("#dNew", body)?.addEventListener("click", async () => {
      if (!(await confirmBox(t("drop_new_q"), t("drop_new")))) return;
      try { await api("drop_new_link"); } catch (e) { fail(e); }
      draw();
    });
    $("#dPoster", body)?.addEventListener("click", async () => {
      try {
        const f = await api("drop_poster");
        close();
        await loadFiles();
        S.current = f.id;
        toast(t("drop_poster_ok"), "ok");
        goPrint();
      } catch (e) { fail(e); }
    });
  };
  draw();
}
function stateBadge(p) {
  const cls = { ready: "ok", busy: "info", problem: "err" }[p.state];
  const flags = p.flags.filter((f) => I18N["st_" + f]).map((f) => t("st_" + f)).join("، ");
  return `<span class="badge ${cls}" title="${esc(flags)}">${flags && p.state !== "ready" ? esc(flags) : t("state_" + p.state)}</span>`;
}
function jobBadge(s) {
  const cls = { completed: "ok", error: "err", cancelled: "mute", attention: "warn", paused: "warn" }[s] || "info";
  return `<span class="badge ${cls}">${t("j_" + s)}</span>`;
}
function settingsCard() {
  const s = S.settings;
  const sw = (key, label, desc) => `<span>${t(label)}</span><label class="check"><span class="switch"><input type="checkbox" data-set="${key}" ${s[key] ? "checked" : ""}><span></span></span><small class="dim">${t(desc)}</small></label>`;
  return `<div class="set-grid">
    <span>${t("language")}</span><select id="setLang"><option value="ar">العربية</option><option value="en">English</option></select>
    ${sw("startup", "set_startup", "set_startup_d")}
    ${sw("tray", "set_tray", "set_tray_d")}
    ${sw("simulate", "set_sim", "set_sim_d")}
    ${sw("open_with", "set_openwith", "set_openwith_d")}
    ${sw("auto_delete_printed", "set_autodel", "set_autodel_d")}
    <span>${t("data_folder")}</span><div class="row"><code class="folder grow" title="${esc(S.home)}">${esc(S.home)}</code><button class="btn sm" data-folder="home">${t("open")}</button></div>
    <span>${t("outputs_folder")}</span><div><button class="btn sm" data-folder="outputs">${t("open")}</button></div>
    <span>${t("office")}</span><span class="${S.office ? "" : "dim"}">${S.office ? t("office_ok", { w: S.office }) : t("office_none")}</span>
    <span>${t("cleanup")}</span><label class="check"><input type="number" min="0" max="365" data-num="cleanup_days" value="${+s.cleanup_days || 0}" style="width:80px"><small class="dim">${t("cleanup_d")}</small></label>
    <span>${t("version")}</span><span class="ltr">${esc(S.version)}</span>
  </div>`;
}
function bindSettings() {
  const sel = $("#setLang");
  if (sel) { sel.value = LANG; sel.onchange = () => setLang(sel.value); }
  $$("[data-set]").forEach((el) => (el.onchange = async () => {
    try { await saveSetting({ [el.dataset.set]: el.checked }, false); } catch (e) { el.checked = !el.checked; }
    updateSimBadge();
  }));
  $$("[data-folder]").forEach((el) => (el.onclick = () => api("open_folder", el.dataset.folder).catch(fail)));
  $$("[data-num]").forEach((el) => (el.onchange = () => {
    el.value = Math.max(0, Math.min(365, parseInt(el.value, 10) || 0));
    saveSetting({ [el.dataset.num]: +el.value }, false).catch(() => {});
  }));
}
async function setLang(l) {
  LANG = l;
  await saveSetting({ lang: l }).catch(() => {});
  applyLang();
  render();
  if (!$("#drawer").classList.contains("hidden")) openSettings();
}

// ================================================================ settings side panel
function openSettings() {
  const d = $("#drawer");
  const grp = (ic, title, body, open = false) =>
    `<details class="group" ${open ? "open" : ""}><summary><span class="g-ic">${ic}</span>${t(title)}</summary><div class="gbody">${body}</div></details>`;
  d.innerHTML = `<div class="drawer-head"><h2 class="grow">${t("settings")}</h2><button class="icon-btn" id="drClose" title="${t("close")}">✕</button></div>
    ${grp(mi("view"), "g_look", `<div class="set-grid"><span>${t("theme")}</span><div class="seg" id="themeSeg">${["light", "dark", "system", "glass"]
      .map((m) => `<button data-m="${m}">${t("th_" + m)}</button>`).join("")}</div>
      <span>${t("language")}</span><div class="seg" id="langSeg"><button data-l="ar">العربية</button><button data-l="en">English</button></div>
      <span>${t("ist")}</span><div><div class="ist-pick" id="istPick" role="radiogroup" aria-label="${t("ist")}">${[1, 2, 3, 4, 5, 6, 7, 8, 9].map((n) =>
        `<button type="button" role="radio" data-ist="${n}" class="ist-opt ist-p${n}"><i aria-hidden="true"><b></b><b></b><b></b></i>${t("ist_" + n)}</button>`).join("")}</div>
        <small class="dim">${t("ist_d")}</small></div></div>`)}
    ${grp(mi("print"), "printer_status", `<div id="prList"></div><p class="hint">${t("printers_note")}</p>`, true)}
    ${grp(mi("settings"), "g_engine", `<div id="engCard"></div>`)}
    ${grp(mi("send"), "src_telegram_t", `<div id="src_telegram"></div>`)}
    ${grp(mi("chat"), "src_whatsapp_t", `<div id="src_whatsapp"></div>`)}
    ${grp(mi("calc"), "calc", `<div id="calcCard"></div>`)}
    ${grp(mi("phone"), "g_mobile", `<div id="mobCard"></div>`)}
    ${grp(mi("list"), "g_general", settingsCard())}`;
  d.classList.remove("hidden");
  $("#drawerBg").classList.remove("hidden");
  $("#drClose").onclick = closeSettings;
  resizable(d, { prop: "--w-drawer", edge: "start", min: 420, max: 960 });   // innerHTML above removed the old handle
  $$("#themeSeg button").forEach((b) => (b.onclick = () => saveSetting({ theme: b.dataset.m }).then(() => applyTheme(b.dataset.m))));
  applyTheme(S.settings.theme || "light");
  const istOn = () => $$("#istPick [data-ist]").forEach((b) => {
    const on = +b.dataset.ist === istNow();
    b.classList.toggle("on", on); b.setAttribute("aria-checked", on);
  });
  istOn();
  $("#istPick").onclick = async (e) => {
    const b = e.target.closest("[data-ist]");
    if (!b) return;
    try { await saveSetting({ inbox_style: +b.dataset.ist }, false); } catch (_) { /* saveSetting showed it */ }
    istOn();
    if (S.tab === "files") drawFileList();
  };
  $$("#langSeg button").forEach((b) => {
    b.classList.toggle("on", b.dataset.l === LANG);
    b.onclick = () => { if (b.dataset.l !== LANG) { closeSettings(); setLang(b.dataset.l); } };
  });
  bindSettings();
  drawSources();
  drawCalc();
  drawMobile();
  Promise.all([loadPrinters(true), loadFiles()]).then(() => { drawPrinters(); drawEngine(); drawSources(); }).catch(fail);
}
async function drawMobile() {
  const card = $("#mobCard");
  if (!card) return;
  let m;
  try { m = await api("mobile_info"); } catch (e) { return fail(e); }
  card.innerHTML = `<label class="check"><span class="switch"><input type="checkbox" id="mobOn" ${m.on ? "checked" : ""}><span></span></span>
      <b>${t("mob_on")}</b></label><p class="hint">${t("mob_on_d")}</p>
    ${m.on ? (m.urls.length ? `<p>${t("mob_open")}</p>${m.urls.map((u) => `<div class="row"><code class="ltr grow mob-url">${esc(u)}</code><button class="btn sm" data-copy="${esc(u)}">${t("copy")}</button></div>`).join("")}`
        : `<p class="note">${t("mob_no_net")}</p>`)
      + `<div class="row" style="margin-top:10px"><span>${t("mob_pin")}:</span><b class="ltr mob-pin">${esc(m.pin)}</b><button class="btn sm ghost" id="mobPin">${t("mob_new_pin")}</button></div>
      <p class="hint">${t("mob_steps")}</p>` : ""}`;
  $("#mobOn").onchange = async (e) => {
    try { await saveSetting({ mobile: e.target.checked }, false); } catch (_) { /* redraw shows the real state */ }
    drawMobile();
  };
  $$("[data-copy]", card).forEach((b) => (b.onclick = () => api("copy_text", b.dataset.copy).then(() => toast(t("copied"), "ok")).catch(fail)));
  $("#mobPin")?.addEventListener("click", async () => {
    if (!(await confirmBox(t("mob_new_pin_q"), t("mob_new_pin")))) return;
    try { await api("mobile_new_pin"); } catch (e) { fail(e); }
    drawMobile();
  });
}
function closeSettings() {
  $("#drawer").classList.add("hidden");
  $("#drawerBg").classList.add("hidden");
  if (S.tab === "print") updateSummary();   // prices may have changed
}
document.addEventListener("keydown", (e) => {
  if (e.key === "Escape" && !$("#modalRoot").children.length && !$("#drawer").classList.contains("hidden")) closeSettings();
});
function drawSources() {
  for (const src of ["telegram", "whatsapp"]) {
    const box = $(`#src_${src}`);
    if (box) box.innerHTML = sourceCard(src);
  }
  $$("#drawer [data-watch]").forEach((el) => (el.onchange = async () => {
    try { await saveSetting({ [`${el.dataset.watch}_watch`]: el.checked }, false); } catch (e) { /* redraw shows the saved state */ }
    drawSources();
  }));
  $$("#drawer [data-change]").forEach((el) => (el.onclick = async () => {
    const src = el.dataset.change;
    try {
      const p = await api("pick_folder", S.settings[`${src}_folder`]);
      if (p) { await saveSetting({ [`${src}_folder`]: p }, false); drawSources(); }
    } catch (e) { fail(e); }
  }));
  $$("#drawer [data-openf]").forEach((el) => (el.onclick = () => api("open_folder", S.settings[`${el.dataset.openf}_folder`]).catch(fail)));
}

// ================================================================ TAB 2: files
function viewFiles() {
  V.innerHTML = `<div id="sub"></div>`;
  drawFileList();
}
function sourceCard(src) {
  const s = S.settings, on = s[`${src}_watch`];
  const n = S.files.filter((f) => f.source === src).length;
  return `<div class="src-card">
    <div class="src-head"><b class="grow">${t("watch")}</b><span class="badge ${on ? "ok" : "mute"}">${t(on ? "st_on" : "st_off")}</span>
      <label class="switch" title="${t("watch")}"><input type="checkbox" data-watch="${src}" ${on ? "checked" : ""}><span></span></label></div>
    <small class="dim">${t(src === "telegram" ? "tg_d" : "wa_d")}</small>
    <div class="folder" title="${esc(s[`${src}_folder`])}">${esc(s[`${src}_folder`])}</div>
    <div class="btn-row"><button class="btn sm" data-change="${src}">${t("change_folder")}</button>
      <button class="btn sm ghost" data-openf="${src}">${t("open")}</button><span class="grow"></span>
      <small class="dim">${t("received_n", { n })}</small></div></div>`;
}
function drawFileList() {
  let flCol = false; try { flCol = localStorage.getItem("copypro.flcol") === "1"; } catch (_) { /* private mode */ }
  $("#sub").innerHTML = `<div class="files-layout${flCol ? " flist-off" : ""}">
  <section class="card flist ist-${istNow()}">
    <div class="row fl-head"><h3 class="step-h grow">${stepH(1, "step_pick")}</h3>
      <button class="icon-btn" id="flHide" title="${t(flCol ? "fl_show" : "fl_hide")}" aria-label="${t(flCol ? "fl_show" : "fl_hide")}">»</button>
      <button class="icon-btn" id="viewTgl"></button>
      <button class="icon-btn" id="flMore" aria-haspopup="menu" title="${t("more")}" aria-label="${t("more")}">${mi("more")}</button></div>
    <div class="seg pst-seg" id="pst" role="tablist" aria-label="${t("pst_work")}"></div>
    <div class="fl-filters">
    <div class="row src-row"><div class="chips" id="srcChips"></div></div>
    <div class="row fl-tools">
      <label class="check" title="${t("select_all")}"><input type="checkbox" id="tickAll">${t("select_all")}</label><span class="grow"></span>
      <select id="when" class="mini-sel" aria-label="${t("when_all")}" title="${t("when_all")}">${["all", "today", "yesterday", "week", "month"].map((k) =>
        `<option value="${k}" ${S.when === k ? "selected" : ""}>${t("when_" + k)}</option>`).join("")}</select>
      <select id="sort" class="mini-sel" aria-label="${t("sort_by")}" title="${t("sort_by")}">${["new", "old", "name", "size", "pages", "source"].map((k) =>
        `<option value="${k}" ${S.sort === k ? "selected" : ""}>${t("sort_" + k)}</option>`).join("")}</select></div>
    </div>
    <div class="table-wrap" title="${t("sel_hint")}"><table><colgroup><col style="width:30px"><col style="width:18px"><col><col style="width:40px"></colgroup>
      <tbody id="rows"></tbody></table></div>
    <div class="sel-bar" role="toolbar" aria-label="${t("sel_bar")}">
      <span id="selInfo" class="hidden"></span>
      <button class="hidden" id="printSel"></button>
      <button class="hidden" id="mergeSel">${t("merge_short")}</button>
      <button class="hidden" id="saveSel" aria-label="${t("save_as")}" title="${t("save_as")}">${mi("save")}</button>
      <button class="hidden danger" id="delSel">${mi("delete")}</button>
      <button class="hidden" id="selNone" aria-label="${t("sel_none")}" title="${t("sel_none")}">✕</button>
    </div>
    <div id="daySum" class="small dim fl-sum"></div>
  </section>
  <section id="viewer" class="viewer-pane"></section>
  <aside id="qprint" class="card qprint" aria-label="${t("qp_title")}"></aside></div>`;
  $("#mergeSel").onclick = async (e) => {
    try {
      e.target.disabled = true;
      const f = await api("merge", S.ticked);
      await loadFiles(); S.current = f.id; S.ticked = [];
      toast(t("use_result"), "ok"); drawRows(); drawViewer();
    } catch (err) { fail(err); } finally { e.target.disabled = false; }
  };
  $("#sort").onchange = (e) => { S.sort = e.target.value; drawRows(); };
  $("#viewTgl").onclick = () => {
    S.fview = S.fview === "cards" ? "list" : "cards";
    try { localStorage.setItem("copypro.fview", S.fview); } catch (_) { /* private mode */ }
    drawRows();
  };
  $("#flHide").onclick = () => {
    const on = !$(".files-layout").classList.contains("flist-off");
    $(".files-layout").classList.toggle("flist-off", on);
    const b = $("#flHide"), lbl = t(on ? "fl_show" : "fl_hide");
    b.title = lbl; b.setAttribute("aria-label", lbl);
    try { localStorage.setItem("copypro.flcol", on ? "1" : "0"); } catch (_) { /* private mode */ }
  };
  $("#when").onchange = (e) => { S.when = e.target.value; drawRows(); };
  $("#pst").onclick = (e) => { const b = e.target.closest("[data-pst]"); if (b) { S.pst = b.dataset.pst; S.ticked = []; drawRows(); } };
  $("#srcChips").onclick = (e) => { const b = e.target.closest("[data-src]"); if (b) { S.src = b.dataset.src; S.ticked = []; drawRows(); } };
  $("#selNone").onclick = () => { S.ticked = []; drawRows(); };
  $("#tickAll").onchange = (e) => { S.ticked = e.target.checked ? filtered().map((f) => f.id) : []; drawRows(); };
  $("#saveSel").onclick = () => saveFiles(S.ticked);
  $("#delSel").onclick = async () => {
    if (!S.ticked.length || !(await confirmBox(t("sel_delete_q", { n: S.ticked.length }), t("delete")))) return;
    try { const n = await api("delete_files", S.ticked); S.ticked = []; toast(t("del_done", { n }), "ok"); await loadFiles(); drawRows(); } catch (e) { fail(e); }
  };
  const delAll = async () => {
    if (!S.inbox.length || !(await confirmBox(t("del_all_q", { n: S.inbox.length }), t("delete")))) return;
    try { const n = await api("delete_files", S.inbox.map((f) => f.id)); S.ticked = []; toast(t("del_done", { n }), "ok"); await loadFiles(); drawRows(); } catch (e) { fail(e); }
  };
  $("#flMore").onclick = (e) => popMenu(e.currentTarget, [
    { icon: "upload", label: t("import"), fn: importDialog },
    "-",
    { icon: "delete", label: t("del_all"), danger: true, off: !S.inbox.length, fn: delAll }]);
  $("#rows").addEventListener("click", onRowClick);
  $("#rows").addEventListener("click", (e) => {
    const b = e.target.closest("[data-grp]");
    const g = b && S.groups?.byKey.get(b.dataset.grp);
    if (!g) return;
    const on = g.ids.every((i) => S.ticked.includes(i));
    S.ticked = on ? S.ticked.filter((i) => !g.ids.includes(i)) : [...S.ticked, ...g.ids.filter((i) => !S.ticked.includes(i))];
    drawRows();
  });
  drawRows();
  drawViewer();
  drawQuickPrint();
  resizable($(".flist"), { prop: "--w-flist", edge: "end", min: 300, max: 620, keep: () => $("#viewer") });   // 300: the work tabs fit whole
}
// the Inbox list's look, chosen in Settings (1-9; CSS .ist-N): 4 is always tiles, 7 always the two-column list
const istNow = () => Math.min(9, Math.max(1, +S.settings?.inbox_style || 1));
// source tabs in the Files list; «الحاسبة» = files added on this PC (drag/drop, import, open-with) and tool results
const SRC_TABS = { all: null, mobile: ["mobile"], telegram: ["telegram"], whatsapp: ["whatsapp"], pc: ["manual", "tool"] };
// work-list tabs: what is still to print / new / printed / everything, with counts in the chosen source
function drawPstTabs() {
  const box = $("#pst");
  if (!box) return;
  const src = SRC_TABS[S.src], mine = S.inbox.filter((f) => !src || src.includes(f.source));
  const n = { new: mine.filter(isNew).length, done: mine.filter((f) => f.printed > 0).length };
  box.innerHTML = ["work", "new", "done", "all"].map((k) => `<button role="tab" data-pst="${k}" class="${S.pst === k ? "on" : ""}"
    aria-selected="${S.pst === k}" title="${t("pst_" + k)}">${t("pst_s_" + k)}${k in n ? `<small class="n">${fmtNum(n[k])}</small>` : ""}</button>`).join("");
}
function drawSrcChips() {
  drawPstTabs();
  const box = $("#srcChips");
  if (!box) return;
  if (!SRC_TABS[S.src] && S.src !== "all") S.src = "all";
  box.innerHTML = Object.entries(SRC_TABS).map(([k, srcs]) => {
    const n = srcs ? S.inbox.filter((f) => srcs.includes(f.source)).length : S.inbox.length;
    return `<button class="chip ${S.src === k ? "on" : ""}" data-src="${k}">${t("srct_" + k)} <small class="dim">${fmtNum(n)}</small></button>`;
  }).join("");
}
function startOf(kind) {
  const d = new Date(); d.setHours(0, 0, 0, 0);
  if (kind === "week") d.setDate(d.getDate() - ((d.getDay() + 1) % 7)); // week starts on Saturday
  if (kind === "month") d.setDate(1);
  return d.getTime() / 1000;
}
function filtered() {
  const q = S.q.trim().toLowerCase();
  const day = startOf("today");
  const range = { all: [0, Infinity], today: [day, Infinity], yesterday: [day - 86400, day], week: [startOf("week"), Infinity], month: [startOf("month"), Infinity] }[S.when];
  const src = SRC_TABS[S.src];
  const list = S.inbox.filter((f) => (!q || f.name.toLowerCase().includes(q)) && f.created >= range[0] && f.created < range[1]
    && (!src || src.includes(f.source)) && (S.pst === "all" || (S.pst === "work" ? S.showOld || !isOld(f) : S.pst === "new" ? isNew(f) : f.printed > 0)));
  const cmp = {
    new: (a, b) => b.created - a.created, old: (a, b) => a.created - b.created, name: (a, b) => a.name.localeCompare(b.name, LANG),
    size: (a, b) => b.size - a.size, pages: (a, b) => b.pages - a.pages, source: (a, b) => a.source.localeCompare(b.source) || b.created - a.created,
  }[S.sort];
  list.sort(cmp);
  return S.pst === "work" ? [...list.filter(isNew), ...list.filter((f) => !isNew(f))] : list;   // still to print first
}
// work list: printed over a day ago (or, from before 2.12, received over a day ago) drops out of view
const isOld = (f) => !isNew(f) && Date.now() / 1000 - (f.printed || f.created) > 86400;
// after sending a job: the next file in the list that is still to print
function nextToPrint() {
  const next = filtered().find((f) => isNew(f) && f.id !== S.current);
  if (!next || S.tab !== "files") return;
  S.current = next.id;
  drawRows(); drawViewer();
}
// Files one customer sent together: next to each other in the newest/oldest order, same source and sender,
// each within 30 min of the one before. Only runs of 2+ make a group (a lone file needs no header).
function fileGroups(list) {
  const byFirst = new Map(), byKey = new Map();
  if (S.sort !== "new" && S.sort !== "old") return { byFirst, byKey };
  const who = (f) => f.sender || srcLabel(f.source);
  let run = [];
  const close = () => {
    if (run.length > 1) {
      const g = { key: `g${run[0].id}`, ids: run.map((f) => f.id), who: who(run[0]), named: !!run[0].sender, source: run[0].source, time: run[0].created };
      byFirst.set(run[0].id, g);
      byKey.set(g.key, g);
    }
    run = [];
  };
  for (const f of list) {
    const last = run[run.length - 1];
    if (last && (f.source !== last.source || (f.sender || "") !== (last.sender || "") || Math.abs(f.created - last.created) > 1800)) close();
    run.push(f);
  }
  close();
  return { byFirst, byKey };
}
const pstBadge = (f) => isNew(f) ? `<span class="badge warn pst">${t("st_new")}</span>`
  : f.printed > 0 ? `<span class="badge ok pst" title="${fmtTime(f.printed)}">${t("st_printed")} ✓</span>` : "";
function drawRows() {
  const rows = $("#rows");
  if (!rows) return;
  drawSrcChips();
  const list = filtered();
  const ist = istNow();
  const cards = ist === 4 || (ist !== 7 && S.fview === "cards");
  rows.closest("table").classList.toggle("cards-mode", cards);
  $("#viewTgl").classList.toggle("hidden", ist === 4 || ist === 7);
  $("#viewTgl").innerHTML = mi(cards ? "list" : "grid");
  $("#viewTgl").title = t(cards ? "view_list" : "view_cards");
  // one customer's files that came in together get a header; clicking it ticks them all
  S.groups = fileGroups(list);
  const head = (f, cardsMode) => {
    const g = S.groups.byFirst.get(f.id);
    if (!g) return "";
    const on = g.ids.every((i) => S.ticked.includes(i));
    const btn = `<button type="button" class="fgroup ${on ? "on" : ""}" data-grp="${g.key}" aria-pressed="${on}">
      <span class="fg-ava" aria-hidden="true">${esc(g.who.slice(0, 1))}</span>
      <span class="fg-txt"><b>${esc(g.who)}</b><small>${g.named ? t("grp_meta", { src: srcLabel(g.source), n: g.ids.length, time: fmtShort(g.time) })
        : t("grp_meta_n", { n: g.ids.length, time: fmtShort(g.time) })}</small></span>
      <span class="fg-pick">${on ? t("grp_unpick") : t("grp_pick")}</span></button>`;
    return cardsMode ? `<div class="fg-wrap">${btn}</div>` : `<tr class="grp-row"><td colspan="4">${btn}</td></tr>`;
  };
  if (cards) {
    rows.innerHTML = list.length ? `<tr><td colspan="4"><div class="fcards">${list.map((f) => {
      const n = S.ticked.indexOf(f.id);
      return head(f, true) + (() => {
      return `<div class="fcard ${f.id === S.current ? "cur" : ""} ${isNew(f) ? "st-new" : "st-done"}" data-id="${f.id}" data-src="${f.source}">
        <div class="fthumb"><img data-th="${f.id}" alt="">
          <label class="fpick"><input type="checkbox" class="tick" ${n >= 0 ? "checked" : ""}>${n >= 0 ? `<b>${n + 1}</b>` : ""}</label>
          <button class="icon-btn danger fdel" data-act="del" title="${t("delete")}">${mi("delete")}</button>
          ${f.kind === "image" ? `<button class="icon-btn ftoids" data-act="toids" title="${t("to_ids")}" aria-label="${t("to_ids")}">${mi("idcard")}</button>` : ""}</div>
        <div class="fcap" title="${esc(f.name)}">${esc(f.name)}</div>
        <div class="fmeta"><span><i class="sdot s-${f.source}"></i>${f.sender && f.source === "mobile" ? esc(f.sender) : srcLabel(f.source)}</span>
          <span>${f.pages} ${t("pages")}</span>${pstBadge(f)}</div></div>`;
      })();
    }).join("")}</div></td></tr>` : `<tr><td colspan="4" class="empty">${S.inbox.length ? t("no_match") : t("no_files")}</td></tr>`;
    loadCardThumbs(rows);
  } else rows.innerHTML = list.map((f, i) => {
    const n = S.ticked.indexOf(f.id);
    const sep = S.pst === "work" && !isNew(f) && (i === 0 || isNew(list[i - 1])) ? `<tr class="sep-row"><td colspan="4">${t("printed_today")}</td></tr>` : "";
    return sep + head(f, false) + `<tr data-id="${f.id}" data-src="${f.source}" class="${f.id === S.current ? "cur" : ""} ${isNew(f) ? "st-new" : "st-done"}">
      <td><input type="checkbox" class="tick" ${n >= 0 ? "checked" : ""}></td><td class="tick-no">${n >= 0 ? n + 1 : ""}</td>
      <td class="fname" title="${esc(f.name)}">${fileIcon(f)}<div class="fn"><span>${esc(f.name)}</span>${pstBadge(f)}
        <small class="dim" title="${fmtTime(f.created)}">${f.pages} ${t("pages")} · ${fmtSize(f.size)}${f.source !== "manual" ? ` · ${srcLabel(f.source)}` : ""} · ${fmtShort(f.created)}</small></div></td>
      <td class="acts">${f.kind === "image" ? `<button class="icon-btn" data-act="toids" title="${t("to_ids")}" aria-label="${t("to_ids")}">${mi("idcard")}</button>` : ""}<button class="icon-btn danger" data-act="del" title="${t("delete")}" aria-label="${t("delete")}">${mi("delete")}</button></td></tr>`;
  }).join("") || `<tr><td colspan="4" class="empty">${S.inbox.length ? t("no_match") : t("no_files")}</td></tr>`;
  if (ist === 7 && !cards && list.length) rows.insertAdjacentHTML("afterbegin", ["new", "done"].map((k) =>
    `<tr class="ist7-h ${k}"><td colspan="4">${t("ist_" + k)} <small>${fmtNum(list.filter((f) => isNew(f) === (k === "new")).length)}</small></td></tr>`).join(""));
  const old = S.pst === "work" ? S.inbox.filter(isOld).length : 0;
  if (old) rows.insertAdjacentHTML("beforeend", `<tr class="sep-row"><td colspan="4"><button type="button" class="btn sm ghost" id="oldTgl">${S.showOld ? t("old_hide") : t("old_show", { n: fmtNum(old) })}</button></td></tr>`);
  $("#oldTgl")?.addEventListener("click", () => { S.showOld = !S.showOld; drawRows(); });
  const pages = list.reduce((a, f) => a + f.pages, 0), size = list.reduce((a, f) => a + f.size, 0);
  $("#daySum").textContent = t("day_sum", { n: list.length, p: fmtNum(pages), s: fmtSize(size) });
  $(".sel-bar")?.classList.toggle("show", S.ticked.length > 0);
  $("#delSel")?.setAttribute("aria-label", t("sel_delete"));
  const si = $("#selInfo");
  si.textContent = t("sel_n", { n: S.ticked.length });
  si.classList.toggle("hidden", !S.ticked.length);
  $("#selNone").classList.toggle("hidden", !S.ticked.length);
  $("#delSel").classList.toggle("hidden", !S.ticked.length);
  $("#saveSel").classList.toggle("hidden", !S.ticked.length);
  $("#mergeSel").classList.toggle("hidden", S.ticked.length < 2);
  const ps = $("#printSel");
  ps.innerHTML = `${mi("print")} ${t("qp_print")}`;
  ps.title = t("print_sel", { n: S.ticked.length });
  ps.classList.toggle("hidden", !S.ticked.length);
  ps.onclick = printSelected;
  $("#tickAll").checked = list.length > 0 && list.every((f) => S.ticked.includes(f.id));
  qpUpdate();
}

// ---------------------------------------------------------------- quick print beside the preview (Files tab)
// The common choices for the file being looked at; the Print tab keeps every option and shares S.form with this.
function qpForm() {
  const fm = S.form || (S.form = { ...FORM0 });
  if (!fm.printer || !S.printers.some((p) => p.name === fm.printer)) {
    const def = S.printers.find((p) => p.default && !p.sim);
    fm.printer = (S.settings.simulate || S.noPrinters || !def) ? SIM : def.name;
  }
  return fm;
}
function qpPayload() {
  const fm = qpForm(), multi = S.ticked.length > 1;
  const files = multi ? [...S.ticked] : (S.current ? [S.current] : []);
  const pages = !multi && S.vsel.fid === S.current ? [...S.vsel.pages].sort((a, b) => a - b) : [];
  fm.what = multi ? "multi" : "current";
  return { printer: fm.printer, files, paper: fm.paper, orientation: fm.orientation, color: fm.color, duplex: fm.duplex,
    range: pages.length ? "list" : "all", range_text: "", pages_list: pages, copies: fm.copies, collate: fm.collate,
    scale: fm.scale, separator: false };
}
async function drawQuickPrint() {
  const box = $("#qprint");
  if (!box) return;
  try { await loadPrinters(); } catch (e) { return fail(e); }
  const fm = qpForm();
  S.qpMulti = S.ticked.length > 1;
  const sel = S.ticked.map(fileById).filter(Boolean);
  const multi = S.qpMulti ? `<div class="qp-multi"><b>${t("qp_multi", { n: sel.length })}</b>
      <span class="dim small">${t("qp_multi_pages", { n: fmtNum(sel.reduce((a, f) => a + f.pages, 0)) })}</span>
      <div class="qp-acts"><button type="button" class="btn sm" data-qa="merge">${t("merge_sel")}</button>
        <button type="button" class="btn sm" data-qa="each">${t("qp_each")}</button>
        <button type="button" class="btn sm" data-qa="save">${mi("save")} ${t("save_as")}</button>
        <button type="button" class="btn sm danger" data-qa="del" aria-label="${t("sel_delete")}" title="${t("sel_delete")}">${mi("delete")}</button></div></div>` : "";
  const seg = (k, a, b, on) => `<div class="seg qp-seg" role="group">
    <button type="button" data-${k}="0" class="${on ? "" : "on"}" aria-pressed="${!on}">${a}</button>
    <button type="button" data-${k}="1" class="${on ? "on" : ""}" aria-pressed="${on}">${b}</button></div>`;
  box.innerHTML = `<h3 class="step-h">${stepH(3, "step_print")}</h3>
    <p class="dim small" id="qpWhat"></p>${multi}
    <label class="field"><span>${t("printer")}</span><select id="qpPrinter">${S.printers.map((p) =>
      `<option value="${esc(p.name)}" ${p.name === fm.printer ? "selected" : ""}>${esc(printerLabel(p.name))} · ${t("state_" + p.state)}</option>`).join("")}</select></label>
    <div class="field"><span>${t("color")}</span>${seg("qc", t("c_mono"), t("c_color"), fm.color)}</div>
    <div class="field"><span>${t("duplex")}</span>${seg("qd", t("qp_one"), t("qp_two"), fm.duplex !== "none")}</div>
    <div class="qp-row2 qp-row-copies">
      <div class="field"><span>${t("copies")}</span><div class="qp-num">
        <button type="button" class="btn sm ghost" id="qpMinus" aria-label="${t("qp_less")}">−</button>
        <input type="number" id="qpCopies" min="1" max="999" value="${fm.copies}" aria-label="${t("copies")}">
        <button type="button" class="btn sm ghost" id="qpPlus" aria-label="${t("qp_more")}">+</button></div></div>
      <button type="button" class="btn sm ghost qp-adv" id="qpAdv" aria-haspopup="dialog" title="${t("qp_adv")}" aria-label="${t("qp_adv")}">${mi("settings")}</button></div>
    <div class="qp-sum"><div class="row small dim"><span id="qpSheets"></span><span class="grow"></span><span id="qpUnit"></span></div>
      <label class="qp-total"><b>${t("qp_total")}</b>
        <input type="text" id="qpPrice" inputmode="numeric" autocomplete="off" aria-label="${t("qp_price_label")}" title="${t("qp_price_hint")}">
        <span class="dim">${esc(S.settings.prices.currency)}</span></label>
      <button type="button" class="btn sm ghost hidden" id="qpReset">${t("qp_price_reset")}</button>
      <span id="qpErr" class="badge err hidden"></span></div>
    <button type="button" class="btn primary big" id="qpSend">${mi("print")} ${t("qp_print")}</button>`;
  // the panel redraws itself (innerHTML above), so its drag handle goes back on each time
  resizable(box, { prop: "--w-qp", edge: "start", min: 210, max: 460, keep: () => $("#viewer") });
  const caps = async () => {
    try {
      const c = await api("printer_caps", fm.printer);
      const two = $('[data-qd="1"]', box);
      two.disabled = !c.duplex;
      if (!c.duplex && fm.duplex !== "none") { fm.duplex = "none"; drawQuickPrint(); }
    } catch (e) { /* the summary reports a real problem */ }
  };
  $("#qpPrinter").onchange = (e) => { fm.printer = e.target.value; caps(); qpUpdate(); };
  $$("[data-qc]", box).forEach((b) => (b.onclick = () => { fm.color = b.dataset.qc === "1"; drawQuickPrint(); }));
  $$("[data-qd]", box).forEach((b) => (b.onclick = () => { fm.duplex = b.dataset.qd === "1" ? "long" : "none"; drawQuickPrint(); }));
  const setCopies = (n) => { fm.copies = Math.max(1, Math.min(999, n || 1)); $("#qpCopies").value = fm.copies; qpUpdate(); };
  $("#qpMinus").onclick = () => setCopies(fm.copies - 1);
  $("#qpPlus").onclick = () => setCopies(fm.copies + 1);
  $("#qpCopies").onchange = (e) => setCopies(parseInt(e.target.value, 10));
  $("#qpAdv").onclick = openAdvPrint;
  // the price box: the computed price, which the owner can overwrite for this customer (a discount, a round sum)
  $("#qpPrice").oninput = (e) => {
    const digits = e.target.value.replace(/[^\d٠-٩]/g, "").replace(/[٠-٩]/g, (d) => "٠١٢٣٤٥٦٧٨٩".indexOf(d));
    S.qpManual = digits ? +digits : null;
    $("#qpReset").classList.toggle("hidden", S.qpManual == null || S.qpManual === S.qpCalc);
  };
  $("#qpPrice").onblur = () => {   // a typed price is rounded to the nearest 250, like the computed one
    if (S.qpManual) S.qpManual = Math.max(250, Math.round(S.qpManual / 250) * 250);   // 100 → 250, not free
    $("#qpReset").classList.toggle("hidden", S.qpManual == null || S.qpManual === S.qpCalc);
    $("#qpPrice").value = fmtNum(S.qpManual ?? S.qpCalc ?? 0);
  };
  $("#qpReset").onclick = () => { S.qpManual = null; $("#qpPrice").value = fmtNum(S.qpCalc ?? 0); $("#qpReset").classList.add("hidden"); };
  $$("[data-qa]", box).forEach((b) => (b.onclick = () => {
    const a = b.dataset.qa;
    if (a === "merge") $("#mergeSel")?.click();
    else if (a === "each") printSelected();
    else if (a === "save") saveFiles(S.ticked);
    else if (a === "del") $("#delSel")?.click();
  }));
  $("#qpSend").onclick = async (e) => {
    const btn = e.currentTarget;
    btn.disabled = true;
    try {
      const r = await api("print", qpPayload());
      toast(t("job_sent"), "ok");
      for (const w of r.warnings) toast(t(w), "");
      refreshStatus();
      if (S.ticked.length < 2) nextToPrint();
    } catch (err) { fail(err); } finally { btn.disabled = false; }
  };
  caps();
  qpUpdate();
}
let qpTimer = null, qpVer = 0;
function qpUpdate() {
  if (!$("#qprint")) return;
  if ((S.ticked.length > 1) !== !!S.qpMulti) { drawQuickPrint(); return; }   // one file <-> several: the panel changes
  clearTimeout(qpTimer);
  qpTimer = setTimeout(async () => {
    if (!$("#qpSend")) return;
    const o = qpPayload(), ver = ++qpVer;
    const f = fileById(S.current);
    $("#qpWhat").textContent = o.files.length > 1 ? t("qp_multi", { n: o.files.length })
      : f ? (o.pages_list.length ? t("qp_pages", { name: f.name, n: o.pages_list.length }) : f.name) : "";   // the viewer already says «pick a file»
    // a typed price belongs to this exact job: another file or setting brings back the computed one
    const key = JSON.stringify(o);
    if (key !== S.qpKey) { S.qpKey = key; S.qpManual = null; $("#qpReset").classList.add("hidden"); }
    const P = S.settings.prices, unit = +P[(o.color ? "color" : "mono") + (o.duplex !== "none" ? "2" : "1")] || 0;
    $("#qpUnit").textContent = t(o.duplex !== "none" ? "qp_unit_sheet" : "qp_unit_face", { p: fmtNum(unit) });
    const show = (sheets, faces, price) => {
      $("#qpSheets").textContent = `${t("sheets_n", { n: fmtNum(sheets) })} · ${t("faces_n", { n: fmtNum(faces) })}`;
      S.qpCalc = price;
      if (document.activeElement !== $("#qpPrice")) $("#qpPrice").value = fmtNum(S.qpManual ?? price);
    };
    if (!o.files.length) { $("#qpSend").disabled = true; show(0, 0, 0); return; }
    try {
      const s = await api("summary", o);
      if (ver !== qpVer || !$("#qpSend")) return;
      show(s.sheets, s.faces, jobPrice(s));
      $("#qpErr").classList.add("hidden");
      $("#qpSend").disabled = false;
    } catch (e) {
      if (ver !== qpVer || !$("#qpSend")) return;
      show(0, 0, 0);
      $("#qpErr").textContent = t(e.code); $("#qpErr").classList.remove("hidden");
      $("#qpSend").disabled = true;
    }
  }, 150);
}

// ---------------------------------------------------------------- panes the owner resizes by dragging
// A pane's width is a CSS variable on <html> (the layout CSS reads it); a thin handle on the pane's edge drags it.
// Each width stops at its own min/max, and never squeezes the `keep` pane under its minimum. Saved across starts;
// a double-click on the handle puts that pane back to its default.
const SIZES_KEY = "copypro.sizes";
const sizes = (() => { try { return JSON.parse(localStorage.getItem(SIZES_KEY) || "{}"); } catch (_) { return {}; } })();
const saveSizes = () => { try { localStorage.setItem(SIZES_KEY, JSON.stringify(sizes)); } catch (_) { /* private mode */ } };
for (const [k, v] of Object.entries(sizes)) if (/^--w-[a-z-]+$/.test(k) && Number.isFinite(v)) document.documentElement.style.setProperty(k, `${v}px`);
// edge: "end" = the side the pane's content ends on (left in Arabic), "start" = the other side
function resizable(pane, { prop, edge, min, max, keep = () => null, keepMin = 300 }) {
  if (!pane || pane.querySelector(":scope > .resizer")) return;
  const root = document.documentElement;
  const h = document.createElement("div");
  h.className = `resizer ${edge}`;
  h.setAttribute("role", "separator");
  h.setAttribute("aria-orientation", "vertical");
  h.title = t("resize_hint");
  pane.appendChild(h);
  h.onpointerdown = (e) => {
    e.preventDefault();
    h.setPointerCapture(e.pointerId);
    const rtl = root.dir === "rtl", x0 = e.clientX, w0 = pane.getBoundingClientRect().width;
    const k0 = keep()?.getBoundingClientRect().width ?? Infinity;
    root.classList.add("resizing");
    h.classList.add("on");
    h.onpointermove = (m) => {
      const dx = m.clientX - x0;
      let w = w0 + ((edge === "end") === rtl ? -dx : dx);
      w = Math.max(min, Math.min(max, w, w0 + (k0 - keepMin)));   // never past the neighbour's minimum
      root.style.setProperty(prop, `${Math.round(w)}px`);
    };
    h.onpointerup = () => {
      h.onpointermove = h.onpointerup = null;
      root.classList.remove("resizing");
      h.classList.remove("on");
      sizes[prop] = Math.round(pane.getBoundingClientRect().width);
      saveSizes();

    };
  };
  h.ondblclick = () => { root.style.removeProperty(prop); delete sizes[prop]; saveSizes(); };
}

// ---------------------------------------------------------------- status bar (bottom of the window)
async function refreshStatus() {
  try { S.jobs = await api("jobs"); } catch (e) { /* keep the last list */ }
  drawStatus();
}
function drawStatus() {
  const bar = $("#statusBar");
  if (!bar) return;
  const real = S.printers.filter((p) => !p.sim);
  const ready = real.filter((p) => p.state === "ready").length;
  const live = (S.jobs || []).filter((j) => !["completed", "error", "cancelled"].includes(j.state)).length;
  // the Print tab's counter: how far the job being printed now has got (sheet done / sheets), and how many wait
  const tab = $('#tabs button[data-tab="print"]');
  if (tab) {
    tab.querySelector(".tab-count")?.remove();
    const run = (S.jobs || []).find((j) => !["completed", "error", "cancelled", "paused"].includes(j.state) && j.total > 0)
      || (S.jobs || []).find((j) => !["completed", "error", "cancelled"].includes(j.state));
    if (run) {
      const c = document.createElement("span");
      c.className = "tab-count";
      const more = live > 1 ? ` +${live - 1}` : "";
      c.textContent = run.total ? `${run.done}/${run.total}${more}` : `…${more}`;
      c.title = run.total ? t("tab_printing", { d: run.done, n: run.total }) : t("working");
      if (run.total) c.style.setProperty("--p", `${Math.round((run.done / run.total) * 100)}%`);
      tab.appendChild(c);
    }
  }
  const phone = !!(S.settings.mobile || S.settings.drop);
  const dot = (ok) => `<i class="sb-dot ${ok ? "ok" : "off"}" aria-hidden="true"></i>`;
  bar.innerHTML = `<span>${dot(ready > 0)}${t("sb_printers", { n: ready, all: real.length })}</span>
    <span>${dot(phone)}${t(phone ? "sb_phone_on" : "sb_phone_off")}</span>
    <span>${t("sb_queue", { n: live })}</span>
    ${S.noPrinters || S.settings.simulate ? `<span class="sb-sim" title="${t("simulated_hint")}">${t("simulated")}</span>` : ""}
    ${S.update ? `<button class="sb-update" id="sbUpdate">${mi("down")} ${t("upd_available", { v: esc(S.update.version) })}</button>` : ""}`;
  $("#sbUpdate")?.addEventListener("click", installUpdate);
}

// ---------------------------------------------------------------- first-run wizard: shop name, prices, printer
// Shown once on a new install (settings.setup_done); «تخطي» or «إنهاء» marks it done. Everything stays editable in Settings.
function firstRunWizard() {
  const P = S.settings.prices, real = S.printers.filter((p) => !p.sim);
  const w = { step: 0, name: S.settings.shop_name || "", prices: { ...P }, printer: (real.find((p) => p.default) || real[0])?.name || "" };
  const bg = document.createElement("div");
  bg.className = "modal-bg";
  bg.innerHTML = `<div class="modal wiz" role="dialog" aria-modal="true" aria-labelledby="wizT"></div>`;
  $("#modalRoot").appendChild(bg);
  const box = $(".wiz", bg);
  const price = (k) => `<label class="field"><span>${t("wiz_" + k)}</span><input type="number" min="0" step="250" data-p="${k}" value="${w.prices[k]}"></label>`;
  const steps = [
    () => `<label class="field"><span>${t("wiz_name")}</span><input type="text" id="wizName" maxlength="60" value="${esc(w.name)}" placeholder="${t("wiz_name_ph")}"></label>
      <p class="hint">${t("wiz_name_hint")}</p>`,
    () => `<div class="f2">${["mono1", "mono2", "color1", "color2"].map(price).join("")}</div>
      <p class="hint">${t("wiz_price_hint", { c: esc(P.currency) })}</p>`,
    () => real.length ? `<div class="radio-list">${real.map((p) => `<label class="check"><input type="radio" name="wizPr" value="${esc(p.name)}" ${p.name === w.printer ? "checked" : ""}>
        ${esc(printerLabel(p.name))} <small class="dim">· ${t("state_" + p.state)}</small></label>`).join("")}</div><p class="hint">${t("wiz_printer_hint")}</p>`
      : `<p class="note">${t("wiz_no_printer")}</p>`,
  ];
  const keep = () => {   // read the current step's fields before moving
    if ($("#wizName", box)) w.name = $("#wizName", box).value.trim().slice(0, 60);
    $$("[data-p]", box).forEach((i) => (w.prices[i.dataset.p] = Math.max(0, Math.round(+i.value || 0))));
    const r = $('input[name="wizPr"]:checked', box);
    if (r) w.printer = r.value;
  };
  const done = async (save) => {
    keep();
    try {
      if (save && w.printer && !real.find((p) => p.name === w.printer)?.default) await api("set_default_printer", w.printer);
      S.settings = await api("save_settings", save ? { shop_name: w.name, prices: w.prices, setup_done: true } : { setup_done: true });
      await loadPrinters(true);
    } catch (e) { return fail(e); }
    bg.remove();
    applyLang();
    if (save) toast(t("wiz_done"), "ok");
  };
  const draw = () => {
    const n = w.step;
    box.innerHTML = `<div class="row"><h3 class="grow" id="wizT" style="margin:0">${t("wiz_title")}</h3><span class="dim small">${n + 1} / 3</span></div>
      <p class="dim">${t(["wiz_s1", "wiz_s2", "wiz_s3"][n])}</p>${steps[n]()}
      <div class="btn-row" style="margin-top:16px"><button class="btn ghost" id="wizSkip">${t("wiz_skip")}</button><span class="grow"></span>
        ${n ? `<button class="btn" id="wizBack">${t("wiz_back")}</button>` : ""}
        <button class="btn primary" id="wizNext">${t(n === 2 ? "wiz_finish" : "wiz_next")}</button></div>`;
    $("#wizSkip", box).onclick = () => done(false);
    if (n) $("#wizBack", box).onclick = () => { keep(); w.step--; draw(); };
    $("#wizNext", box).onclick = () => { keep(); if (n === 2) done(true); else { w.step++; draw(); } };
    $("input", box)?.focus();
  };
  draw();
}

// ---------------------------------------------------------------- updates from GitHub (core/update.py)
// checked shortly after start and every 6 hours; installing always asks first and warns while something prints
async function checkUpdate() {
  try { S.update = await api("update_check"); } catch (e) { S.update = null; }
  drawStatus();
}
async function installUpdate() {
  const u = S.update;
  if (!u) return;
  const busy = (S.jobs || []).some((j) => !["completed", "error", "cancelled"].includes(j.state));
  const ok = await confirmBox(`${t("upd_q", { v: esc(u.version), now: esc(S.version) })}${busy ? `<p class="note">${t("upd_busy")}</p>` : ""}
    ${u.notes ? `<p class="dim small" style="white-space:pre-line">${esc(u.notes)}</p>` : ""}`, t("upd_go"));
  if (!ok) return;
  toast(t("upd_downloading"), "", null, 60000);
  try {
    const r = await api("update_install");
    toast(r.installed ? t("upd_closing") : t("upd_dev"), "ok", null, 8000);
  } catch (e) { fail(e); }
}

// ---------------------------------------------------------------- print several files (each its own settings)
async function printSelected() {
  const rows = S.ticked.map(fileById).filter(Boolean).map((f) => ({ fid: f.id, copies: 1, color: false, duplex: "none", range: "" }));
  if (!rows.length) return;
  await loadPrinters().catch(fail);
  const def = S.printers.find((p) => p.default && !p.sim);
  let printer = S.form?.printer || ((S.settings.simulate || S.noPrinters || !def) ? SIM : def.name);
  let paper = S.form?.paper || "A4";
  const opt = (v, label, sel) => `<option value="${v}" ${String(sel) === String(v) ? "selected" : ""}>${label}</option>`;
  const colorSel = (v) => `<select data-k="color">${opt("0", t("c_mono"), v ? 1 : 0)}${opt("1", t("c_color"), v ? 1 : 0)}</select>`;
  const duplexSel = (v) => `<select data-k="duplex">${["none", "long", "short"].map((d) => opt(d, t("d_" + d), v)).join("")}</select>`;
  const body = `
    <div class="f2" style="margin-bottom:10px">
      <label class="field"><span>${t("printer")}</span><select id="bPrinter">${S.printers.map((p) => opt(p.name, `${esc(printerLabel(p.name))} — ${t("state_" + p.state)}`, printer)).join("")}</select></label>
      <label class="field"><span>${t("paper")}</span><select id="bPaper">${PAPERS.map((p) => opt(p, p, paper)).join("")}</select></label>
    </div>
    <div class="table-wrap" style="max-height:52vh"><table class="batch"><thead><tr><th>#</th><th>${t("col_file")}</th><th>${t("copies")}</th><th>${t("color")}</th>
      <th>${t("duplex")}</th><th>${t("col_range")}</th><th>${t("col_sheets")}</th><th>${t("price")}</th><th></th></tr></thead>
      <tbody id="bRows"></tbody>
      <tfoot><tr class="apply-all"><td></td><td><b>${t("apply_all")}</b></td><td><input type="number" min="1" max="999" id="aCopies" placeholder="—"></td>
        <td><select id="aColor"><option value="">—</option>${opt("0", t("c_mono"))}${opt("1", t("c_color"))}</select></td>
        <td><select id="aDuplex"><option value="">—</option>${["none", "long", "short"].map((d) => opt(d, t("d_" + d))).join("")}</select></td>
        <td colspan="4"><button class="btn sm" id="aApply">${t("apply_all")}</button></td></tr></tfoot></table></div>
    <div class="summary" style="margin-top:10px"><span class="dim">${t("summary")}</span><b id="bSheets">—</b><span id="bFaces" class="dim"></span>
      <span class="sum-price"><span class="dim">${t("price")}</span> <b id="bPrice">—</b></span></div>`;
  const done = modal(t("batch_t", { n: rows.length }), body,
    [{ label: t("cancel"), value: false }, { label: t("print_all"), cls: "primary", value: true }], true);
  const m = $("#modalRoot .modal-bg:last-child");
  const goBtn = $$(".btn-row .btn", m).pop();
  const results = new Map();
  let timer = null;
  const items = () => rows.map((r) => ({
    printer, paper, files: [r.fid], copies: r.copies, color: r.color, duplex: r.duplex,
    range: r.range.trim() ? "custom" : "all", range_text: r.range, orientation: "auto", scale: "auto", collate: true,
  }));
  const draw = () => {
    $("#bRows", m).innerHTML = rows.map((r, i) => {
      const f = fileById(r.fid);
      return `<tr data-i="${i}"><td class="tick-no">${i + 1}</td>
        <td class="fname" title="${esc(f.name)}">${fileIcon(f)}${esc(f.name)} <small class="dim">(${f.pages})</small></td>
        <td><input type="number" min="1" max="999" data-k="copies" value="${r.copies}" style="width:64px"></td>
        <td>${colorSel(r.color)}</td><td>${duplexSel(r.duplex)}</td>
        <td><input type="text" class="ltr" data-k="range" value="${esc(r.range)}" placeholder="${t("range_ph")}" style="width:110px"></td>
        <td data-out="sheets">—</td><td data-out="price">—</td>
        <td class="acts"><button class="icon-btn" data-mv="-1" title="${t("move_up")}" ${i ? "" : "disabled"}>▲</button>
          <button class="icon-btn" data-mv="1" title="${t("move_down")}" ${i < rows.length - 1 ? "" : "disabled"}>▼</button>
          <button class="icon-btn danger" data-rm title="${t("remove")}">✕</button></td></tr>`;
    }).join("");
    refresh();
  };
  const refresh = () => { clearTimeout(timer); timer = setTimeout(computeAll, 200); };
  const computeAll = async () => {
    const list = items();
    let sheets = 0, faces = 0, price = 0, bad = false;
    await Promise.all(list.map(async (o, i) => {
      const tr = $(`#bRows tr[data-i="${i}"]`, m);
      try {
        const s = await api("summary", o);
        sheets += s.sheets; faces += s.faces; price += jobPrice(s);
        if (tr) { $("[data-out=sheets]", tr).textContent = fmtNum(s.sheets); $("[data-out=price]", tr).textContent = fmtNum(jobPrice(s)); }
      } catch (e) {
        bad = true;
        if (tr) { $("[data-out=sheets]", tr).innerHTML = `<span class="badge err">${t(e.code)}</span>`; $("[data-out=price]", tr).textContent = "—"; }
      }
    }));
    $("#bSheets", m).textContent = t("sheets_n", { n: fmtNum(sheets) });
    $("#bFaces", m).textContent = t("faces_n", { n: fmtNum(faces) });
    $("#bPrice", m).textContent = `${fmtNum(price)} ${S.settings.prices.currency}`;
    goBtn.disabled = bad || !rows.length;
    goBtn.textContent = t("print_all") + ` (${rows.length})`;
  };
  $("#bRows", m).addEventListener("input", (e) => {
    const k = e.target.dataset.k, r = rows[+e.target.closest("tr").dataset.i];
    if (!k) return;
    r[k] = k === "copies" ? parseInt(e.target.value, 10) || 0 : k === "color" ? e.target.value === "1" : e.target.value;
    refresh();
  });
  $("#bRows", m).addEventListener("click", (e) => {
    const b = e.target.closest("button"); if (!b) return;
    const i = +b.closest("tr").dataset.i;
    if (b.dataset.mv) { const j = i + +b.dataset.mv; [rows[i], rows[j]] = [rows[j], rows[i]]; }
    else if (b.hasAttribute("data-rm")) rows.splice(i, 1);
    draw();
  });
  $("#bPrinter", m).onchange = (e) => { printer = e.target.value; refresh(); };
  $("#bPaper", m).onchange = (e) => { paper = e.target.value; refresh(); };
  $("#aApply", m).onclick = () => {
    const c = parseInt($("#aCopies", m).value, 10), col = $("#aColor", m).value, dup = $("#aDuplex", m).value;
    for (const r of rows) { if (c > 0) r.copies = c; if (col) r.color = col === "1"; if (dup) r.duplex = dup; }
    draw();
  };
  draw();
  if (!(await done) || !rows.length) return;
  const first = fileById(rows[0].fid).name;
  try {
    const r = await api("print_batch", items(), rows.length > 1 ? `${first} +${rows.length - 1}` : first);
    toast(t("batch_sent", { n: rows.length }), "ok", { label: t("show_jobs"), fn: () => goPrint() });
    for (const w of r.warnings) toast(t(w));
  } catch (e) { fail(e); }
}
// first-page pictures for the card view; kept per file version so redraws do not reload them
const THUMBS = new Map();
let thumbObs = null;
function loadCardThumbs(root) {
  thumbObs?.disconnect();
  thumbObs = new IntersectionObserver((ents) => {
    for (const en of ents) {
      if (!en.isIntersecting) continue;
      thumbObs.unobserve(en.target);
      const f = fileById(+en.target.dataset.th), key = f && `${f.id}:${f.size}:${f.pages}`;
      if (!f) continue;
      if (THUMBS.has(key)) { en.target.src = THUMBS.get(key); continue; }
      api("page_img", f.id, 0, THUMB_W).then((src) => { THUMBS.set(key, src); en.target.src = src; }).catch(() => {});
    }
  }, { root: root.closest(".table-wrap"), rootMargin: "200px" });
  $$("img[data-th]", root).forEach((img) => {
    const f = fileById(+img.dataset.th), key = f && `${f.id}:${f.size}:${f.pages}`;
    if (key && THUMBS.has(key)) img.src = THUMBS.get(key); else thumbObs.observe(img);
  });
}
async function moveToIds(id) {   // send an inbox photo straight to «الهويات» for cropping
  try { await api("set_area", [id], "ids"); toast(t("to_ids_done"), "ok"); await loadFiles(); drawRows(); drawViewer(); }
  catch (e) { fail(e); }
}

// ---------------------------------------------------------------- «الموبايل» tab
// Everything that arrives from a phone (customer link + phone capture) waits here;
// the shop taps a file and picks where it goes.
function mobCard(f) {
  const thumb = (f.kind === "image" || f.kind === "pdf") ? `<img data-th="${f.id}" alt="">` : fileIcon(f);
  return `<div class="fcard mob-card" data-id="${f.id}" data-src="${f.source}" tabindex="0" role="button" aria-label="${esc(f.name)}">
    <div class="fthumb">${thumb}</div>
    <div class="fcap" title="${esc(f.name)}">${esc(f.name)}</div>
    <div class="fmeta"><span><i class="sdot s-${f.source}"></i>${f.sender ? esc(f.sender) : srcLabel(f.source)}</span>
      <span>${f.pages} ${t("pages")} · ${fmtShort(f.created)}</span></div></div>`;
}
function viewMobile() {
  const files = S.mobile || [];
  V.innerHTML = `<section class="mob-pane">
    <header class="mob-head">
      <h2>${mi("phone")} <span>${t("tab_mobile")}</span></h2>
      <small class="dim">${files.length ? `${t("mob_count", { n: fmtNum(files.length) })} · ${t("mob_move_hint")}` : ""}</small>
    </header>
    <div class="table-wrap mob-wrap">${files.length
      ? `<div class="fcards">${files.map(mobCard).join("")}</div>`
      : `<div class="mob-empty"><span class="mob-empty-ic">${mi("phone")}</span><p>${t("mob_empty")}</p></div>`}</div></section>`;
  loadCardThumbs(V);
  $$(".mob-card[data-id]", V).forEach((c) => {
    const open = () => openMobMenu(c, +c.dataset.id);
    c.onclick = open;
    c.onkeydown = (e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); open(); } };
  });
}
function openMobMenu(anchor, id) {
  const f = fileById(id);
  if (!f) return;
  popMenu(anchor, [
    { icon: "inbox", label: t("to_inbox"), fn: () => moveFromMobile(id, null, "to_inbox_done") },
    ...(f.kind === "image" ? [{ icon: "idcard", label: t("to_ids"), fn: () => moveFromMobile(id, "ids", "to_ids_done") }] : []),
    "-",
    { icon: "delete", danger: true, label: t("delete"), fn: async () => {
        if (!(await confirmBox(t("sel_delete_q", { n: 1 }), t("delete")))) return;
        try { await api("delete_files", [id]); toast(t("del_done", { n: 1 }), "ok"); await loadFiles(); viewMobile(); } catch (e) { fail(e); }
    } },
  ]);
}
async function moveFromMobile(id, area, doneKey) {
  try { await api("set_area", [id], area); toast(t(doneKey), "ok"); await loadFiles(); viewMobile(); } catch (e) { fail(e); }
}
async function onRowClick(e) {
  const tr = e.target.closest("[data-id]");
  if (!tr) return;
  const id = +tr.dataset.id;
  const act = e.target.closest("[data-act]")?.dataset.act;
  if (e.target.classList.contains("tick")) {
    const list = filtered().map((f) => f.id);
    if (e.shiftKey && S.anchor != null && list.includes(S.anchor)) {
      const [a, b] = [list.indexOf(S.anchor), list.indexOf(id)].sort((x, y) => x - y);
      for (const x of list.slice(a, b + 1)) if (!S.ticked.includes(x)) S.ticked.push(x);
    } else if (S.ticked.includes(id)) S.ticked = S.ticked.filter((x) => x !== id);
    else S.ticked.push(id);
    S.anchor = id;
    drawRows();
    return;
  }
  if (act === "del") return deleteFile(id);
  if (act === "toids") return moveToIds(id);
  if (S.current === id) return;
  S.current = id;   // plain click: show this file in the viewer beside the list
  $$("#rows [data-id]").forEach((r) => r.classList.toggle("cur", +r.dataset.id === id));
  drawViewer();
}
async function deleteFile(id) {
  if (!(await confirmBox(t("sel_delete_q", { n: 1 }), t("delete")))) return;
  try { await api("delete_files", [id]); await loadFiles(); drawRows(); drawViewer(); } catch (err) { fail(err); }
}
async function renameFile(id) {
  const f = fileById(id);
  const name = await modal(t("rename"), `<label class="field"><span>${t("new_name")}</span><input type="text" id="rn" value="${esc(f.name)}"></label>`,
    [{ label: t("cancel"), value: null }, { label: t("save"), cls: "primary", value: (bg) => $("#rn", bg).value }]);
  if (!name || name === f.name) return;
  try { await api("rename", id, name); await loadFiles(); drawRows(); drawViewer(); } catch (err) { fail(err); }
}
async function drawLog() {
  let log;
  try { log = await api("import_log"); } catch (e) { return fail(e); }
  const day = startOf("today");
  const list = log.filter((x) => S.logSrc === "all" || x.source === S.logSrc);
  const okCount = log.filter((x) => x.status === "ok").length;
  $("#sub").innerHTML = `<div class="card">
    <div class="toolbar">
      <span class="badge info">${t("log_total")}: ${okCount}</span>
      <span class="badge mute">${t("log_today")}: ${log.filter((x) => x.status === "ok" && x.time >= day).length}</span>
      <div class="chips">${["all", "manual", "telegram", "whatsapp", "tool"].map((k) =>
        `<button class="chip ${S.logSrc === k ? "on" : ""}" data-ls="${k}">${k === "all" ? t("when_all") : srcLabel(k)}</button>`).join("")}</div>
      <span class="grow"></span><button class="btn sm danger ghost" id="clearLog">${t("clear_log")}</button></div>
    <div class="table-wrap"><table><thead><tr><th>${t("col_file")}</th><th>${t("col_source")}</th><th>${t("col_from")}</th><th>${t("col_time")}</th><th>${t("col_state")}</th></tr></thead>
    <tbody>${list.map((x) => `<tr><td class="fname" title="${esc(x.name)}">${esc(x.name)}</td><td>${srcLabel(x.source)}</td><td>${esc(x.sender || "—")}</td>
      <td>${fmtTime(x.time)}</td><td>${logState(x)}</td></tr>`).join("") || `<tr><td colspan="5" class="empty">${t("log_empty")}</td></tr>`}</tbody></table></div></div>`;
  $$("[data-ls]").forEach((b) => (b.onclick = () => { S.logSrc = b.dataset.ls; drawLog(); }));
  $("#clearLog").onclick = async () => {
    if (await confirmBox(t("clear_log_q"), t("clear_log"))) { try { await api("clear_log"); drawLog(); } catch (e) { fail(e); } }
  };
}
function logState(x) {
  if (x.status === "dup") return `<span class="badge warn">${t("log_dup", { old: esc(x.note) })}</span>`;
  if (x.status === "error") return `<span class="badge err">${t("log_err", { e: t(x.note) })}</span>`;
  return x.in_ws ? `<span class="badge ok">${t("log_in_ws")}</span>` : `<span class="badge mute">${t("log_deleted")}</span>`;
}

// ---------------------------------------------------------------- importing
async function afterImport(results, retry) {
  let ok = 0;
  if (S.tab === "ids") {   // photos added on the IDs tab (button or drag) stay there, out of the Inbox
    const mine = results.map((r) => r.status === "ok" ? r.file : null).filter((f) => f && f.kind === "image");
    if (mine.length) try { await api("set_area", mine.map((f) => f.id), "ids"); } catch (e) { fail(e); }
  }
  for (const r of results) {
    if (r.status === "ok") { ok++; S.current = r.file.id; }
    else if (r.status === "dup") toast(t("dup_from", { name: esc(r.name), old: esc(r.dup_of.name) }), "", { label: t("import_again"), fn: () => retry(r) });
    else toast(`${esc(r.name)}: ${t(r.error)}`, "err");
  }
  if (ok) toast(t("imported_n", { n: ok }), "ok");
  await loadFiles();
  if (S.tab === "files" || S.tab === "viewer" || S.tab === "ids") render();
}
async function importDialog() {
  try {
    const res = await api("import_dialog");
    await afterImport(res, async (r) => afterImport([await api("import_path", r.src, "manual")], () => {}));
  } catch (e) { fail(e); }
}
const readB64 = (file) => new Promise((res, rej) => {
  const fr = new FileReader();
  fr.onload = () => res(String(fr.result).split(",")[1] || "");
  fr.onerror = () => rej(fr.error);
  fr.readAsDataURL(file);
});
async function importDropped(fileList) {
  const results = [];
  const byName = {};
  for (const f of fileList) {
    byName[f.name] = f;
    try { results.push(await api("import_data", f.name, await readB64(f), S.tab === "ids")); } catch (e) { fail(e); }   // IDs tab: no duplicate check
  }
  await afterImport(results, async (r) => {
    try { await afterImport([await api("import_data", r.name, await readB64(byName[r.name]), true)], () => {}); } catch (e) { fail(e); }
  });
}
let dragDepth = 0;
window.addEventListener("dragenter", (e) => { if (e.dataTransfer?.types?.includes("Files")) { dragDepth++; $("#dropOverlay").classList.remove("hidden"); } });
window.addEventListener("dragleave", () => { if (--dragDepth <= 0) { dragDepth = 0; $("#dropOverlay").classList.add("hidden"); } });
window.addEventListener("dragover", (e) => e.preventDefault());
window.addEventListener("drop", (e) => {
  e.preventDefault();
  dragDepth = 0;
  $("#dropOverlay").classList.add("hidden");
  if (e.dataTransfer?.files?.length) importDropped([...e.dataTransfer.files]);
});

// ---------------------------------------------------------------- viewer (beside the file list)
let thumbObserver = null;
async function drawViewer() {
  const box = $("#viewer");
  if (!box) return;
  const f = fileById(S.current);
  if (!f) { box.innerHTML = `<div class="card empty"><h3 class="step-h">${stepH(2, "step_edit")}</h3>${t("pick_file")}</div>`; qpUpdate(); return; }
  if (S.vsel.fid !== f.id) S.vsel = { fid: f.id, pages: new Set() };
  let info;
  try { info = await api("file_info", f.id); } catch (e) { return fail(e); }
  if (S.current !== f.id || !$("#viewer")) return;   // another file was clicked meanwhile
  const portrait = info.sizes.some(([w, h]) => h > w);
  const tickedImgs = S.ticked.map(fileById).filter((x) => x && x.kind === "image");
  const imgCount = tickedImgs.length || (f.kind === "image" ? 1 : 0);
  box.innerHTML = `
  <div class="card vhead">
    <h3 class="step-h">${stepH(2, "step_edit")}</h3>
    <div class="row"><div class="grow" style="min-width:0"><b class="fname-big" title="${esc(f.name)}">${esc(f.name)}</b>
      <small class="dim">${f.pages} ${t("pages")} · ${fmtSize(f.size)} · ${srcLabel(f.source)} · ${fmtTime(f.created)}</small></div>
      <button class="btn sm" id="vPreview" title="${t("preview_file_d")}">${mi("view")} ${t("preview_file")}</button>
      <button class="btn sm ghost" id="vMore" aria-haspopup="menu" title="${t("more")}" aria-label="${t("more")}">${mi("more")}</button></div>
    <div class="cmdbar">
      <span class="badge info" id="pgSel"></span>
      ${ddBtn("ddSel", "select", t("dd_select"))}
      ${ddBtn("ddRot", "rotate", t("dd_rotate"), 'data-need-sel')}
      ${ddBtn("ddPages", "page", t("tools_pages"), 'data-need-sel')}
      <button class="btn sm" id="pgUndo" ${info.undo ? "" : "disabled"}>${mi("undo")} ${t("undo")}${info.undo ? ` (${info.undo})` : ""}</button>
      <span class="sep"></span>
      ${ddBtn("ddTools", "tools", t("tools_file"))}
      <span class="zoom" role="group" aria-label="${t("zoom")}">
        <button class="btn sm" id="zOut" aria-label="${t("zoom_out")}" title="${t("zoom_out")} (Ctrl + ${t("wheel")})">${mi("zoomout")}</button>
        <output id="zVal">${pageZoom}%</output>
        <button class="btn sm" id="zIn" aria-label="${t("zoom_in")}" title="${t("zoom_in")} (Ctrl + ${t("wheel")})">${mi("zoomin")}</button></span>
    </div>
  </div>
  <div class="pages" id="pages">${Array.from({ length: f.pages }, (_, i) => `
    <div class="pg ${S.vsel.pages.has(i) ? "sel" : ""}" data-i="${i}" draggable="true"><span class="chk">✓</span><div class="thumb"><img data-src="${i}" alt=""></div><small>${i + 1}</small></div>`).join("")}</div>
  <p class="hint">${t("pg_hint")}</p>`;
  const drawSel = () => {
    $("#pgSel").textContent = t("pg_sel_n", { n: S.vsel.pages.size });
    $$(".pg").forEach((el) => el.classList.toggle("sel", S.vsel.pages.has(+el.dataset.i)));
    $$("[data-need-sel]").forEach((b) => (b.disabled = !S.vsel.pages.size));
    qpUpdate();   // the quick print panel prints just the picked pages
  };
  drawSel();
  $("#vMore").onclick = (e) => popMenu(e.currentTarget, [
    { icon: "save", label: t("save_as"), fn: () => saveFiles([f.id]) },
    { icon: "rename", label: t("rename"), fn: () => renameFile(f.id) },
    ...(f.kind === "image" ? [{ icon: "idcard", label: t("to_ids"), fn: async () => {   // a card photo that came into the Inbox
      try { await api("set_area", [f.id], "ids"); toast(t("to_ids_done"), "ok"); await loadFiles(); drawRows(); drawViewer(); } catch (err) { fail(err); }
    } }] : []),
    "-",
    { icon: "delete", label: t("delete"), danger: true, fn: () => deleteFile(f.id) }]);
  $("#ddSel").onclick = (e) => popMenu(e.currentTarget, [
    { icon: "select", label: t("select_all"), fn: () => { S.vsel.pages = new Set([...Array(f.pages).keys()]); drawSel(); } },
    { label: t("sel_none"), off: !S.vsel.pages.size, fn: () => { S.vsel.pages.clear(); drawSel(); } }]);
  const edited = async (call) => {   // true when the edit went through
    try {
      await call();
      S.vsel.pages.clear();
      await loadFiles();
      drawRows();
      drawViewer();
      return true;
    } catch (e) { fail(e); return false; }
  };
  const pageOp = async (op, a = 0) => {
    const pages = [...S.vsel.pages];
    if (op === "delete" && !(await confirmBox(t("confirm_delete_pages", { n: pages.length }), t("delete")))) return;
    edited(() => api("page_op", f.id, op, pages, a, null));
  };
  $("#ddRot").onclick = (e) => popMenu(e.currentTarget, [
    { label: `↺ ${t("rot_left")}`, fn: () => pageOp("rotate", 270) },
    { label: `↻ ${t("rot_right")}`, fn: () => pageOp("rotate", 90) },
    { label: `⇅ ${t("rot_180")}`, fn: () => pageOp("rotate", 180) }]);
  $("#ddPages").onclick = (e) => popMenu(e.currentTarget, [
    { icon: "copy", label: t("dup_pages"), fn: () => pageOp("duplicate") },
    "-",
    { icon: "delete", label: t("del_pages"), danger: true, fn: () => pageOp("delete") }]);
  $("#pgUndo").onclick = () => edited(() => api("page_undo", f.id));
  $("#pages").onclick = (e) => {
    const pg = e.target.closest(".pg"); if (!pg) return;
    const i = +pg.dataset.i;
    S.vsel.pages.has(i) ? S.vsel.pages.delete(i) : S.vsel.pages.add(i);
    drawSel();
  };
  $("#pages").ondblclick = (e) => { const pg = e.target.closest(".pg"); if (pg) bigPreview(f, +pg.dataset.i); };
  $("#zOut").onclick = () => setZoom(pageZoom - ZOOM_STEP);
  $("#zIn").onclick = () => setZoom(pageZoom + ZOOM_STEP);
  $("#zVal").ondblclick = () => setZoom(100);
  $("#pages").addEventListener("wheel", (e) => {
    if (!e.ctrlKey) return;
    e.preventDefault();   // Ctrl + wheel zooms the pages, not the whole window
    setZoom(pageZoom + (e.deltaY < 0 ? ZOOM_STEP : -ZOOM_STEP));
  }, { passive: false });
  $("#vPreview").onclick = () => bigPreview(f, S.vsel.pages.size ? Math.min(...S.vsel.pages) : 0);
  // drag a page onto another to move it there
  let dragFrom = null;
  $("#pages").ondragstart = (e) => { const pg = e.target.closest(".pg"); if (pg) { dragFrom = +pg.dataset.i; e.dataTransfer.effectAllowed = "move"; } };
  $("#pages").ondragover = (e) => {
    if (dragFrom == null) return;
    e.preventDefault(); e.stopPropagation();
    $$(".pg.drop").forEach((x) => x.classList.remove("drop"));
    e.target.closest(".pg")?.classList.add("drop");
  };
  $("#pages").ondrop = (e) => {
    if (dragFrom == null) return;
    e.preventDefault(); e.stopPropagation();
    const to = e.target.closest(".pg") ? +e.target.closest(".pg").dataset.i : null;
    const from = dragFrom; dragFrom = null;
    $$(".pg.drop").forEach((x) => x.classList.remove("drop"));
    if (to == null || to === from) return;
    const order = [...Array(f.pages).keys()];
    order.splice(to, 0, order.splice(from, 1)[0]);
    edited(() => api("page_op", f.id, "move", [], 0, order));
  };
  $("#pages").ondragend = () => { dragFrom = null; $$(".pg.drop").forEach((x) => x.classList.remove("drop")); };
  thumbObserver?.disconnect();
  thumbObserver = new IntersectionObserver((ents) => {
    for (const en of ents) {
      if (!en.isIntersecting) continue;
      const img = en.target;
      thumbObserver.unobserve(img);
      // a page already drawn at this size comes from memory: coming back to a file shows it at once
      const key = `${f.id}:${f.size}:${f.pages}:${img.dataset.src}:${pageImgW()}`;
      if (PAGE_IMGS.has(key)) { img.src = PAGE_IMGS.get(key); continue; }
      api("page_img", f.id, +img.dataset.src, pageImgW()).then((src) => { img.src = src; cacheImg(PAGE_IMGS, key, src); }).catch(() => {});
    }
  }, { root: V, rootMargin: "300px" });
  $$("img[data-src]").forEach((img) => thumbObserver.observe(img));

  const busy = async (btn, fn) => {
    const label = btn.innerHTML; btn.disabled = true; btn.textContent = t("working");
    try { await fn(); } catch (e) { fail(e); } finally { btn.disabled = false; btn.innerHTML = label; }
  };
  const useResult = async (file) => { await loadFiles(); S.current = file.id; toast(t("use_result"), "ok"); drawRows(); drawViewer(); };
  const tb = $("#ddTools");
  const stack = () => busy(tb, async () => {
    if (portrait) toast(t("stack_note"));
    const n = f.pages;
    await edited(async () => {
      const r = await api("stack", f.id);
      toast(t("stack_done", { n, m: r.file.pages }), "ok");
    });
  });
  const compress = (lvl) => busy(tb, async () => {
    const r = await api("compress", f.id, lvl);
    if (!r.changed) return toast(t("cmp_none"));
    toast(t("cmp_done", { a: fmtSize(r.before), b: fmtSize(r.after) }), "ok");
    await useResult(r.file);
  });
  tb.onclick = () => popMenu(tb, [
    { icon: "brush", label: t("clean_t"), fn: () => openClean(f, [...S.vsel.pages].sort((a, b) => a - b), edited) },
    { label: `▭▭ → ▤ ${t("stack_t")}`, fn: stack },
    "-",
    ...["light", "medium", "strong"].map((k) => ({ label: `${t("cmp_btn")}: ${t("cmp_" + k)}`, fn: () => compress(k) })),
    ...(imgCount ? ["-", { label: t("img_btn", { n: imgCount }), fn: () => busy(tb, async () => useResult(await api("images_to_pdf", tickedImgs.length ? tickedImgs.map((x) => x.id) : [f.id]))) }] : [])]);
}
async function saveFiles(ids) {
  try {
    const folder = await api("save_as", ids);
    if (folder) toast(t("saved_n", { n: ids.length }), "ok", { label: t("open"), fn: () => api("open_folder", folder).catch(fail) });
  } catch (e) { fail(e); }
}
// «🧹 تنظيف»: smart / whiten / remove shadow / invert, the sheet found and cut out of a phone photo (local AI model),
// tilt, specks, faint text, punch holes; page by page with before|after, or all at once
const CLEAN_MODES = ["auto", "whiten", "shadow", "invert"];
const CLEAN_KEY = "copypro.clean";
function openClean(f, sel, edited) {
  const saved = (() => { try { return JSON.parse(localStorage.getItem(CLEAN_KEY)) || {}; } catch (_) { return {}; } })();
  const o = { mode: "auto", crop: "auto", deskew: true, despeckle: true, bold: false, keep_color: true, holes: false, strength: 3, fit: false, same: false, ...saved };
  let page = sel[0] ?? 0, scope = sel.length ? "sel" : "all", ver = 0, quad = null;
  const quads = {}, done = new Set(), n = f.pages;
  const box = (k) => `<label class="check"><input type="checkbox" data-o="${k}" ${o[k] ? "checked" : ""}>${t("clean_" + k)}</label>`;
  const bg = document.createElement("div");
  bg.className = "modal-bg";
  bg.innerHTML = `<div class="modal wide clean-dlg"><div class="row"><h3 class="grow" style="margin:0">${mi("brush")} ${t("clean_t")} — ${esc(f.name)}</h3><button class="icon-btn" data-x>✕</button></div>
    <div class="row" style="gap:10px;flex-wrap:wrap"><button class="omnifix-btn" id="clOmni" title="${esc(t("clean_omnifix_d"))}">⚡ ${t("clean_omnifix")}</button>
      <div class="seg" id="clMode">${CLEAN_MODES.map((m) => `<button data-m="${m}">${t("clean_" + m)}</button>`).join("")}</div>
      <span class="dim" id="clUsed"></span></div>
    <p class="hint" id="clHint"></p>
    <div class="clean-body"><div>
      <div class="row clean-nav"><button class="icon-btn" id="clPrev" title="${t("clean_prev_p")}">›</button><span id="clPage"></span>
        <button class="icon-btn" id="clNext" title="${t("clean_next_p")}">‹</button><span class="grow"></span><span class="dim" id="clInfo"></span></div>
      <div class="clean-cmp"><figure><div class="cl-wrap" id="clWrap"><img id="clBefore" alt=""><svg id="clPoly"><polygon></polygon></svg>
          ${[0, 1, 2, 3].map((i) => `<span class="cl-dot" data-c="${i}"></span>`).join("")}</div><figcaption>${t("before")}</figcaption></figure>
        <figure><img id="clAfter" alt=""><figcaption>${t("after")}</figcaption></figure></div>
      <div class="cl-strip" id="clStrip">${Array.from({ length: n }, (_, i) => `<button class="cl-th" data-p="${i}"><img alt=""><b>${i + 1}</b></button>`).join("")}</div>
    </div><div class="clean-side">
      <h4>${t("clean_ai")}</h4>
      <div class="seg" id="clCrop"><button data-c="auto">${t("clean_crop_auto")}</button><button data-c="none">${t("clean_crop_none")}</button></div>
      <p class="hint">${t("clean_crop_d")}</p>
      <button class="btn sm ghost hidden" id="clResetQ">${t("clean_reset_q")}</button>
      ${box("same")}${box("deskew")}
      <h4>${t("clean_fix")}</h4>${box("despeckle")}${box("bold")}${box("keep_color")}${box("holes")}
      <label class="field"><span>${t("clean_strength")} <b id="clStrV">${o.strength}</b></span><input type="range" min="1" max="5" step="1" id="clStr" value="${o.strength}"></label>
      <h4>${t("clean_cut")}</h4>${box("fit")}
    </div></div>
    <div class="row" style="gap:16px;margin-top:10px;flex-wrap:wrap">
      <label class="check"><input type="radio" name="clScope" value="this" ${scope === "this" ? "checked" : ""}>${t("clean_this")}</label>
      <label class="check"><input type="radio" name="clScope" value="sel" ${sel.length ? "" : "disabled"} ${scope === "sel" ? "checked" : ""}>${t("clean_sel", { n: sel.length })}</label>
      <label class="check"><input type="radio" name="clScope" value="all" ${scope === "all" ? "checked" : ""}>${t("clean_all", { n })}</label>
      <span class="grow"></span><button class="btn" id="clStep">${t("clean_next")}</button><button class="btn primary" id="clApply">${t("clean_apply")}</button></div></div>`;
  $("#modalRoot").appendChild(bg);
  const close = () => { bg.remove(); document.removeEventListener("keydown", key); io.disconnect(); };
  const key = (e) => {
    if (e.key === "Escape") close();
    else if (e.target.matches?.("input[type=range]")) return;
    else if (e.key === "ArrowLeft" || e.key === "PageDown") go(page + 1);    // RTL: left is forward
    else if (e.key === "ArrowRight" || e.key === "PageUp") go(page - 1);
  };
  document.addEventListener("keydown", key);
  $$("[data-x]", bg).forEach((b) => (b.onclick = close));
  const remember = () => { try { localStorage.setItem(CLEAN_KEY, JSON.stringify(o)); } catch (_) { /* private mode */ } };
  // what the window sends: the shared corners (same crop) or each page's own dragged corners
  const opts = () => ({ crop: o.crop, deskew: o.deskew, despeckle: o.despeckle, bold: o.bold, keep_color: o.keep_color,
    holes: o.holes, strength: o.strength, fit: o.fit, quad: o.same ? quads.all ?? null : null, quads: o.same ? {} : quads });
  const myQuad = () => (o.same ? quads.all : quads[page]) ?? null;
  const drawQuad = () => {   // the 4 dots and the outline over «before», at the corners used
    const on = o.crop === "auto" && quad;
    $("#clPoly", bg).classList.toggle("hidden", !on);
    $$(".cl-dot", bg).forEach((d, i) => {
      d.classList.toggle("hidden", !on);
      if (on) { d.style.left = `${quad[i][0] * 100}%`; d.style.top = `${quad[i][1] * 100}%`; }
    });
    if (on) {
      const r = $("#clBefore", bg).getBoundingClientRect();
      $("#clPoly polygon", bg).setAttribute("points", quad.map(([x, y]) => `${x * r.width},${y * r.height}`).join(" "));
    }
    $("#clResetQ", bg).classList.toggle("hidden", !myQuad());
  };
  const show = async () => {
    $$("#clMode button", bg).forEach((b) => b.classList.toggle("on", b.dataset.m === o.mode));
    $$("#clCrop button", bg).forEach((b) => b.classList.toggle("on", b.dataset.c === o.crop));
    $("#clOmni", bg).classList.toggle("on", o.mode === "auto" && o.crop === "auto" && o.deskew && o.despeckle && o.bold && o.keep_color && o.holes);
    $("#clHint", bg).textContent = t("clean_" + o.mode + "_d");
    $("#clPage", bg).textContent = t("clean_page", { i: page + 1, n });
    $("#clPrev", bg).disabled = page === 0; $("#clNext", bg).disabled = page >= n - 1;
    $$(".cl-th", bg).forEach((b) => { b.classList.toggle("cur", +b.dataset.p === page); b.classList.toggle("done", done.has(+b.dataset.p)); });
    $(`.cl-th[data-p="${page}"]`, bg)?.scrollIntoView({ block: "nearest", inline: "nearest" });
    const v = ++ver;
    $("#clAfter", bg).style.opacity = 0.4;
    try {
      const r = await api("clean_preview", f.id, page, o.mode, { ...opts(), quad: myQuad(), quads: {} });
      if (v !== ver) return;
      quad = r.quad;
      $("#clBefore", bg).src = r.before; $("#clAfter", bg).src = r.after; $("#clAfter", bg).style.opacity = 1;
      $("#clUsed", bg).textContent = o.mode === "auto" ? t("clean_used", { m: t("clean_" + r.mode) }) : "";
      $("#clInfo", bg).textContent = o.crop === "auto" && !r.quad ? t("clean_no_paper") : Math.abs(r.angle) >= 0.3 ? t("clean_angle", { a: r.angle }) : "";
      if (o.crop === "auto" && !quad) quad = [[0.04, 0.04], [0.96, 0.04], [0.96, 0.96], [0.04, 0.96]];   // dots to drag by hand
      $("#clBefore", bg).decode().then(drawQuad, drawQuad);
    } catch (e) { fail(e); }
  };
  const go = (p) => { if (p >= 0 && p < n && p !== page) { page = p; show(); } };
  // dragging a corner: that page's own crop (or every page's, with «same crop»)
  $$(".cl-dot", bg).forEach((d) => (d.onpointerdown = (e) => {
    e.preventDefault();
    d.setPointerCapture(e.pointerId);
    const i = +d.dataset.c, r = $("#clBefore", bg).getBoundingClientRect(), clamp = (v) => Math.min(1, Math.max(0, v));
    d.onpointermove = (m) => { quad[i] = [clamp((m.clientX - r.left) / r.width), clamp((m.clientY - r.top) / r.height)]; drawQuad(); };
    d.onpointerup = () => {
      d.onpointermove = d.onpointerup = null;
      const q = quad.map(([x, y]) => [+x.toFixed(4), +y.toFixed(4)]);
      if (o.same) quads.all = q; else quads[page] = q;
      show();
    };
  }));
  $("#clResetQ", bg).onclick = () => { if (o.same) delete quads.all; else delete quads[page]; show(); };
  const syncControls = () => {   // reflect o into the checkboxes and the strength slider (show() only syncs the segments)
    $$("[data-o]", bg).forEach((c) => (c.checked = !!o[c.dataset.o]));
    $("#clStr", bg).value = o.strength; $("#clStrV", bg).textContent = o.strength;
  };
  $("#clOmni", bg).onclick = () => {   // «تحسين خارق»: one tap turns on the full auto clean-up, then preview
    Object.assign(o, { mode: "auto", crop: "auto", deskew: true, despeckle: true, bold: true, keep_color: true, holes: true, strength: 3 });
    syncControls(); remember(); show();
  };
  $("#clMode", bg).onclick = (e) => { const b = e.target.closest("[data-m]"); if (b) { o.mode = b.dataset.m; remember(); show(); } };
  $("#clCrop", bg).onclick = (e) => { const b = e.target.closest("[data-c]"); if (b) { o.crop = b.dataset.c; remember(); show(); } };
  $$("[data-o]", bg).forEach((c) => (c.onchange = () => { o[c.dataset.o] = c.checked; remember(); show(); }));
  $("#clStr", bg).oninput = (e) => { $("#clStrV", bg).textContent = e.target.value; };
  $("#clStr", bg).onchange = (e) => { o.strength = +e.target.value; remember(); show(); };
  $("#clPrev", bg).onclick = () => go(page - 1);
  $("#clNext", bg).onclick = () => go(page + 1);
  $("#clStrip", bg).onclick = (e) => { const b = e.target.closest("[data-p]"); if (b) go(+b.dataset.p); };
  $$("input[name=clScope]", bg).forEach((r) => (r.onchange = () => { scope = r.value; }));
  // page pictures for the strip, loaded as they scroll into view
  const io = new IntersectionObserver((es) => es.forEach((en) => {
    if (!en.isIntersecting) return;
    io.unobserve(en.target);
    api("page_img", f.id, +en.target.dataset.p, 90).then((u) => ($("img", en.target).src = u)).catch(() => {});
  }), { root: $("#clStrip", bg) });
  $$(".cl-th", bg).forEach((b) => io.observe(b));
  const busy = (btn, on, label) => { btn.disabled = on; btn.textContent = on ? t("working") : label; };
  $("#clStep", bg).onclick = async (e) => {   // this page now, then the next one
    busy(e.target, true);
    const ok = await edited(() => api("clean_pages", f.id, [page], o.mode, opts()));
    busy(e.target, false, t("clean_next"));
    if (!ok) return;
    done.add(page);
    const th = $(`.cl-th[data-p="${page}"] img`, bg);
    api("page_img", f.id, page, 90).then((u) => (th.src = u)).catch(() => {});
    if (page < n - 1) go(page + 1); else { toast(t("clean_done"), "ok"); close(); }
  };
  $("#clApply", bg).onclick = async (e) => {
    busy(e.target, true);
    const pages = scope === "this" ? [page] : scope === "sel" ? sel : [];
    if (await edited(() => api("clean_pages", f.id, pages, o.mode, opts()))) { toast(t("clean_done"), "ok"); close(); }
    else busy(e.target, false, t("clean_apply"));
  };
  show();
}
const THUMB_W = Math.min(400, Math.round(190 * (window.devicePixelRatio || 1)));   // tiles are ~150 px wide
// page pictures already drawn (key includes the file's size and page count, so an edited file is drawn again)
const PAGE_IMGS = new Map();
function cacheImg(map, key, src, max = 400) {   // the oldest goes first once there are max pictures (~15 MB)
  map.set(key, src);
  if (map.size > max) map.delete(map.keys().next().value);
}
// page zoom in the Files preview: tile width = 150 px x zoom %; remembered; pictures are fetched sharp for that width
const ZOOM_MIN = 50, ZOOM_MAX = 300, ZOOM_STEP = 25;
let pageZoom = (() => { try { return +localStorage.getItem("copypro.zoom") || 100; } catch (_) { return 100; } })();
const pageImgW = () => Math.min(1600, Math.round(190 * (pageZoom / 100) * (window.devicePixelRatio || 1)));
document.documentElement.style.setProperty("--pg", `${Math.round(150 * pageZoom / 100)}px`);
function setZoom(z) {
  const before = pageImgW();
  pageZoom = Math.max(ZOOM_MIN, Math.min(ZOOM_MAX, z));
  try { localStorage.setItem("copypro.zoom", String(pageZoom)); } catch (_) { /* private mode */ }
  document.documentElement.style.setProperty("--pg", `${Math.round(150 * pageZoom / 100)}px`);
  if ($("#zVal")) $("#zVal").textContent = `${pageZoom}%`;
  if (pageImgW() > before * 1.2) { clearTimeout(setZoom.t); setZoom.t = setTimeout(drawViewer, 250); }   // bigger tiles: sharper pictures
}
// large view of one file, page by page (← → keys, Esc)
async function bigPreview(f, i) {
  const bg = document.createElement("div");
  bg.className = "modal-bg";
  bg.innerHTML = `<div class="modal wide"><div class="row" style="justify-content:space-between"><b>${esc(f.name)}</b><span id="bpN" class="dim"></span></div>
    <div class="preview"><img id="bpImg" alt=""></div>
    <div class="btn-row"><button class="btn" id="bpPrev">${t("prev")}</button><button class="btn" id="bpNext">${t("next")}</button><button class="btn primary" id="bpClose">${t("close")}</button></div></div>`;
  $("#modalRoot").appendChild(bg);
  const show = async () => {
    $("#bpN", bg).textContent = t("page_of", { i: i + 1, n: f.pages });
    try { $("#bpImg", bg).src = await api("page_img", f.id, i, 1100); } catch (e) { fail(e); }
  };
  const close = () => { bg.remove(); document.removeEventListener("keydown", key); };
  const key = (e) => {
    if (e.key === "Escape") close();
    if (e.key === "ArrowLeft" || e.key === "ArrowRight") { const fwd = (e.key === "ArrowLeft") === (LANG === "ar"); i = Math.max(0, Math.min(f.pages - 1, i + (fwd ? 1 : -1))); show(); }
  };
  document.addEventListener("keydown", key);
  $("#bpPrev", bg).onclick = () => { if (i > 0) { i--; show(); } };
  $("#bpNext", bg).onclick = () => { if (i < f.pages - 1) { i++; show(); } };
  $("#bpClose", bg).onclick = close;
  bg.addEventListener("mousedown", (e) => { if (e.target === bg) close(); });
  show();
}

// ================================================================ TAB 4: print
const PAPERS = ["A4", "A3", "A5", "Letter", "Legal"];
async function viewPrint() {
  const sub = `<div class="subtabs">${["print", "log"].map((k) =>
    `<button class="chip ${S.psub === k ? "on" : ""}" data-psub="${k}">${t("sub_" + k)}</button>`).join("")}</div>`;
  const bindSub = () => $$("[data-psub]").forEach((b) => (b.onclick = () => { S.psub = b.dataset.psub; viewPrint().catch(fail); }));
  if (S.psub === "log") { V.innerHTML = `${sub}<div id="sub"></div>`; bindSub(); return drawLog(); }
  await Promise.all([loadFiles(), loadPrinters()]);
  V.innerHTML = `${sub}<div class="print-grid">${pformHTML()}
  <div class="right-col">
    <section class="card"><h3>${mi("view")} ${t("preview_btn")}<small class="dim" id="pvInfo"></small><span class="grow"></span>
      <button class="btn sm ghost" id="pPreview" title="${t("preview_t")}">⤢ ${t("preview_big")}</button></h3><div id="pvBox" class="pv-inline"></div></section>
    <section class="card"><h3><button class="btn sm ghost" id="jobsToggle" title="${t("jobs_toggle")}">${S.jobsHidden ? "▸" : "▾"}</button>${t("jobs_t")}</h3>
      <div id="jobsBox" class="${S.jobsHidden ? "hidden" : ""}"></div></section>
  </div></div>`;
  $("#jobsToggle").onclick = (e) => {
    S.jobsHidden = !S.jobsHidden;
    try { localStorage.setItem("jobsHidden", S.jobsHidden ? "1" : ""); } catch (_) {}
    $("#jobsBox").classList.toggle("hidden", S.jobsHidden);
    e.currentTarget.textContent = S.jobsHidden ? "▸" : "▾";
  };
  $("#pPreview").onclick = printPreview;
  bindSub();
  resizable($("#pform"), { prop: "--w-pform", edge: "end", min: 300, max: 640, keep: () => $(".right-col") });
  bindPrintForm();
  refreshJobs();
}
// the full print form (#pform): in the Log tab, and in the side panel «خيارات متقدمة» opened from the Inbox
function pformHTML() {
  const cur = fileById(S.current);
  const multi = S.ticked.length > 1;
  const fm = S.form || (S.form = { ...FORM0 });
  if (!fm.printer || !S.printers.some((p) => p.name === fm.printer)) {
    const def = S.printers.find((p) => p.default && !p.sim);
    fm.printer = (S.settings.simulate || S.noPrinters || !def) ? SIM : def.name;
  }
  if (fm.what === "multi" && !multi) fm.what = "current";
  const vselN = S.vsel.fid === S.current ? S.vsel.pages.size : 0;
  if (fm.range === "list" && !vselN) fm.range = "all";
  const opt = (v, label, sel) => `<option value="${v}" ${String(sel) === String(v) ? "selected" : ""}>${label}</option>`;
  return `<section class="card print-form" id="pform"><h3>${mi("print")} ${t("print_center")}</h3>
    <div class="summary"><span class="dim">${t("summary")}</span><b id="sumSheets">—</b><span id="sumFaces" class="dim"></span><span id="sumErr" class="badge err hidden"></span>
      <span class="sum-price"><span class="dim">${t("price")}</span> <b id="sumPrice">—</b></span></div>
    <div class="field"><span>${t("presets")}</span><div class="presets" id="presets"></div><small class="dim">${t("preset_hint")}</small></div>
    <div class="field"><span>${t("what_to_print")}</span>
      <label class="check"><input type="radio" name="what" value="current" ${fm.what === "current" ? "checked" : ""} ${cur ? "" : "disabled"}>${cur ? t("pr_current", { name: esc(cur.name) }) : t("pick_file")}</label>
      <label class="check"><input type="radio" name="what" value="multi" ${fm.what === "multi" ? "checked" : ""} ${multi ? "" : "disabled"}>${t("pr_multi", { n: S.ticked.length })}</label></div>
    <label class="field"><span>${t("printer")}</span><select id="pPrinter">${S.printers.map((p) => opt(p.name, `${esc(printerLabel(p.name))}${p.default ? " ★" : ""} — ${t("state_" + p.state)}`, fm.printer)).join("")}</select></label>
    <div class="f2">
      <label class="field"><span>${t("paper")}</span><select id="pPaper">${PAPERS.map((p) => opt(p, p, fm.paper)).join("")}</select></label>
      <label class="field"><span>${t("orientation")}</span><select id="pOrient">${["auto", "portrait", "landscape"].map((o) => opt(o, t("o_" + o), fm.orientation)).join("")}</select></label>
      <label class="field"><span>${t("color")}</span><select id="pColor">${opt("0", t("c_mono"), fm.color ? 1 : 0)}${opt("1", t("c_color"), fm.color ? 1 : 0)}</select></label>
      <label class="field"><span>${t("duplex")}</span><select id="pDuplex">${["none", "long", "short"].map((d) => opt(d, t("d_" + d), fm.duplex)).join("")}</select></label>
    </div>
    <div class="field" id="rangeBox"><span>${t("page_range")}</span>
      <div class="row"><label class="check"><input type="radio" name="range" value="all" ${fm.range === "all" ? "checked" : ""}>${t("r_all")}</label>
      <label class="check"><input type="radio" name="range" value="custom" ${fm.range === "custom" ? "checked" : ""}>${t("r_custom")}</label>
      <input type="text" id="pRange" class="ltr" style="width:120px" placeholder="${t("range_ph")}" value="${esc(fm.range_text)}"></div>
      <label class="check"><input type="radio" name="range" value="list" ${fm.range === "list" ? "checked" : ""} ${vselN ? "" : "disabled"}>${t("r_list", { n: vselN })}</label></div>
    <div class="f2">
      <label class="field"><span>${t("copies")}</span><input type="number" id="pCopies" min="1" max="999" value="${fm.copies}"></label>
      <label class="field"><span>${t("scale")}</span><div class="row"><select id="pScale" class="grow">${["auto", "fit", "actual", "pct"].map((s) =>
        opt(s, t("s_" + s), /^\d+$/.test(fm.scale) ? "pct" : fm.scale)).join("")}</select>
        <input type="number" id="pScalePct" min="25" max="400" step="5" style="width:70px" class="${/^\d+$/.test(fm.scale) ? "" : "hidden"}"
          value="${/^\d+$/.test(fm.scale) ? fm.scale : 90}" title="%"></div></label>
    </div>
    <label class="check"><input type="checkbox" id="pCollate" ${fm.collate ? "checked" : ""}>${t("collate")}</label>
    <label class="check" id="sepBox"><input type="checkbox" id="pSep" ${fm.separator ? "checked" : ""}>${t("separator")}</label>
    <div id="capNote" class="note hidden"></div>
    <button class="btn primary big" id="pSend">${t("send")}</button>
  </section>`;
}
// «خيارات متقدمة» from the Inbox: the same full form in the side panel, without leaving the file
async function openAdvPrint() {
  try { await loadPrinters(); } catch (e) { return fail(e); }
  const d = $("#drawer");
  d.innerHTML = `<div class="drawer-head"><h2 class="grow">${t("qp_adv")}</h2>
      <button class="btn sm ghost" id="pPreview" title="${t("preview_t")}">${mi("view")} ${t("preview_big")}</button>
      <button class="icon-btn" id="drClose" title="${t("close")}" aria-label="${t("close")}">✕</button></div>
    ${pformHTML()}
    <section class="card"><h3>${t("preview_btn")}<small class="dim" id="pvInfo"></small></h3><div id="pvBox" class="pv-inline"></div></section>`;
  d.classList.remove("hidden");
  $("#drawerBg").classList.remove("hidden");
  $("#drClose").onclick = closeSettings;
  $("#pPreview").onclick = printPreview;
  resizable(d, { prop: "--w-drawer", edge: "start", min: 420, max: 960 });
  bindPrintForm();
}
function readForm() {
  const fm = S.form;
  fm.what = $("input[name=what]:checked")?.value || "current";
  fm.printer = $("#pPrinter").value;
  fm.paper = $("#pPaper").value;
  fm.orientation = $("#pOrient").value;
  fm.color = $("#pColor").value === "1";
  fm.duplex = $("#pDuplex").value;
  fm.range = $("input[name=range]:checked")?.value || "all";
  fm.range_text = $("#pRange").value;
  fm.copies = parseInt($("#pCopies").value, 10) || 0;
  fm.collate = $("#pCollate").checked;
  // "pct" sends the percentage itself, e.g. "90"
  fm.scale = $("#pScale").value === "pct" ? String(Math.max(25, Math.min(400, parseInt($("#pScalePct").value, 10) || 100))) : $("#pScale").value;
  $("#pScalePct").classList.toggle("hidden", $("#pScale").value !== "pct");
  fm.separator = $("#pSep").checked;
  const multi = fm.what === "multi";
  const files = multi ? [...S.ticked] : (S.current ? [S.current] : []);
  return {
    printer: fm.printer, files, paper: fm.paper, orientation: fm.orientation, color: fm.color, duplex: fm.duplex,
    range: multi ? "all" : fm.range, range_text: fm.range_text, pages_list: [...S.vsel.pages].sort((a, b) => a - b),
    copies: fm.copies, collate: fm.collate, scale: fm.scale, separator: multi && fm.separator,
  };
}
let sumTimer = null;
function bindPrintForm() {
  const form = $("#pform");
  const update = () => { clearTimeout(sumTimer); sumTimer = setTimeout(updateSummary, 150); };
  form.addEventListener("input", update);
  form.addEventListener("change", (e) => { if (e.target.id === "pPrinter") { checkCaps(); drawEngine(); } update(); });
  $("#pRange").addEventListener("focus", () => { $("input[name=range][value=custom]").checked = true; });
  $("#pSend").onclick = sendPrint;
  checkCaps();
  updateSummary();
  drawPresets();
}

// ---------------------------------------------------------------- ready print buttons (presets)
const PRESET_KEYS = ["printer", "paper", "orientation", "color", "duplex", "copies", "collate", "scale"];
const presetDesc = (o) => [o.paper, o.color ? t("c_color") : t("c_mono"), t("d_" + o.duplex), `× ${o.copies}`, printerLabel(o.printer)].join(" · ");
function drawPresets() {
  const box = $("#presets");
  if (!box) return;
  const P = S.settings.presets || [];
  box.innerHTML = P.map((p, i) => `<button class="preset" data-pi="${i}" title="${esc(presetDesc(p.opts))}">${mi("print")} ${esc(p.name)}<span class="x" data-pdel="${i}" title="${t("delete")}">✕</span></button>`).join("")
    + `<button class="btn sm ghost" id="presetSave">${t("preset_save")}</button>`;
  $("#presetSave").onclick = async () => {
    const o = readForm();
    const name = await modal(t("preset_save"), `<p class="dim">${esc(presetDesc(o))}</p><label class="field"><span>${t("preset_name")}</span>
      <input type="text" id="pn" placeholder="${t("preset_ph")}"></label>`,
      [{ label: t("cancel"), value: null }, { label: t("save"), cls: "primary", value: (bg) => $("#pn", bg).value.trim() }]);
    if (!name) return;
    const opts = Object.fromEntries(PRESET_KEYS.map((k) => [k, o[k]]));
    await saveSetting({ presets: [...P, { name, opts }] }, false).catch(() => {});
    drawPresets();
  };
  box.onclick = async (e) => {
    const del = e.target.closest("[data-pdel]");
    if (del) {
      const i = +del.dataset.pdel;
      if (await confirmBox(t("preset_del_q", { name: esc(P[i].name) }), t("delete"))) {
        await saveSetting({ presets: P.filter((_, j) => j !== i) }).catch(() => {});
        drawPresets();
      }
      return;
    }
    const b = e.target.closest("[data-pi]");
    if (!b) return;
    const o = P[+b.dataset.pi].opts;
    // apply the saved setup to the form, then print the selected file at once
    const set = (sel, v) => { const el = $(sel); if (el && v !== undefined) el.value = v; };
    if (S.printers.some((p) => p.name === o.printer)) set("#pPrinter", o.printer);
    set("#pPaper", o.paper); set("#pOrient", o.orientation); set("#pColor", o.color ? "1" : "0");
    set("#pDuplex", o.duplex); set("#pCopies", o.copies);
    if (/^\d+$/.test(o.scale || "")) { set("#pScale", "pct"); set("#pScalePct", o.scale); } else set("#pScale", o.scale);
    $("#pCollate").checked = o.collate !== false;
    await checkCaps();
    await updateSummary();
    if (!$("#pSend").disabled) sendPrint();
  };
}
async function checkCaps() {
  const name = $("#pPrinter").value, note = $("#capNote");
  const dup = $("#pDuplex");
  try {
    const caps = await api("printer_caps", name);
    const msgs = [];
    $$("option", dup).forEach((o) => (o.disabled = o.value !== "none" && !caps.duplex));
    if (!caps.duplex) { if (dup.value !== "none") dup.value = "none"; msgs.push(`${t("cap_duplex")}: ${t("not_supported")}`); }
    if (!caps.color) msgs.push(t("cap_mono"));
    if (caps.papers.length) $$("#pPaper option").forEach((o) => (o.disabled = !caps.papers.includes(o.value)));
    note.textContent = msgs.join(" · ");
    note.classList.toggle("hidden", !msgs.length);
  } catch (e) { note.classList.add("hidden"); }
}
async function updateSummary() {
  if (!$("#pform")) return;
  const o = readForm();
  $("#sepBox").classList.toggle("hidden", o.files.length < 2);
  $("#rangeBox").classList.toggle("hidden", o.files.length > 1);
  const err = $("#sumErr");
  $("#sumPrice").textContent = "—";
  if (!o.files.length) { $("#sumSheets").textContent = "—"; $("#pSend").disabled = true; return; }
  try {
    const s = await api("summary", o);
    S.lastSummary = s;
    $("#sumSheets").textContent = t("sheets_n", { n: fmtNum(s.sheets) });
    $("#sumFaces").textContent = t("faces_n", { n: fmtNum(s.faces) });
    $("#sumPrice").textContent = `${fmtNum(jobPrice(s))} ${S.settings.prices.currency}`;
    err.classList.add("hidden");
    $("#pSend").disabled = false;
    clearTimeout(pvTimer);   // the preview re-composes the whole job: wait until the clicking/typing stops
    pvTimer = setTimeout(() => drawInlinePreview(o), 400);
  } catch (e) {
    S.lastSummary = null;
    $("#sumSheets").textContent = "—";
    $("#sumFaces").textContent = "";
    err.textContent = t(e.code);
    err.classList.remove("hidden");
    $("#pSend").disabled = true;
    pvVer++; pvKey = ""; clearTimeout(pvTimer);
    if ($("#pvBox")) { $("#pvBox").innerHTML = ""; $("#pvInfo").textContent = ""; }
  }
  if (S.calcMode === "auto") drawCalc();
}
// live preview next to the form: one copy, same layout the printer gets; refreshed with the summary
// shortcut: re-composes the whole job on every change; fine for shop-size files, slow for many hundreds of pages
let pvVer = 0, pvObs = null, pvTimer = null, pvKey = "", pvLast = null;
const PV_IMGS = new Map();   // the current print preview's pictures, by face; cleared when the job changes
async function drawInlinePreview(o) {
  // only what changes the sheets; copies and printer do not change one copy's layout
  const key = JSON.stringify([o.files.map((id) => { const f = fileById(id); return f && [id, f.size, f.pages]; }), o.paper, o.orientation, o.color, o.duplex, o.range, o.range_text, o.pages_list, o.scale, o.separator]);
  if (key === pvKey && $("#pvBox")?.children.length) return;
  // back on the Print tab with the same job: reuse the last layout and pictures instead of re-composing it
  const same = key === pvKey && pvLast;
  if (!same) PV_IMGS.clear();
  pvKey = key;
  const ver = ++pvVer;
  let p = same ? pvLast : null;
  if (!p) {
    try { p = await api("preview", o); } catch (e) { if (ver === pvVer && $("#pvBox")) $("#pvBox").innerHTML = `<div class="empty">${t(e.code)}</div>`; pvLast = null; return; }
    pvLast = p;
  }
  const box = $("#pvBox");
  if (ver !== pvVer || !box) return;
  const per = p.duplex ? 2 : 1;
  $("#pvInfo").textContent = " · " + t("preview_info", { s: fmtNum(p.sheets), f: fmtNum(p.faces) });
  box.className = "pv-inline" + (p.color ? "" : " mono");
  box.innerHTML = Array.from({ length: p.faces }, (_, i) => `<figure><img data-pv="${i}" alt="">
    <figcaption>${t("preview_sheet", { n: Math.floor(i / per) + 1 })}${p.duplex ? " · " + t(i % 2 ? "preview_back" : "preview_front") : ""}</figcaption></figure>`).join("");
  pvObs?.disconnect();
  pvObs = new IntersectionObserver((ents) => {
    for (const en of ents) {
      if (!en.isIntersecting) continue;
      pvObs.unobserve(en.target);
      const i = +en.target.dataset.pv;
      if (PV_IMGS.has(i)) { en.target.src = PV_IMGS.get(i); continue; }
      api("preview_img", i, 360).then((src) => { if (ver === pvVer) { en.target.src = src; PV_IMGS.set(i, src); } }).catch(() => {});
    }
  }, { root: box, rootMargin: "300px" });
  $$("img[data-pv]", box).forEach((img) => pvObs.observe(img));
}
// same rule as the calculator: one-sided per face, two-sided per sheet, rounded to the nearest 250
function jobPrice(s) {
  const P = S.settings.prices, k = s.color ? "color" : "mono";
  return Math.round((s.one_sided * (+P[k + "1"] || 0) + s.two_sided * (+P[k + "2"] || 0)) / 250) * 250;
}
async function sendPrint() {
  const btn = $("#pSend");
  btn.disabled = true;
  try {
    const r = await api("print", readForm());
    idRestoreForm();
    toast(t("job_sent"), "ok");
    for (const w of r.warnings) toast(t(w), "");
    refreshJobs();
    if ($("#drawer #pform")) { closeSettings(); nextToPrint(); }
  } catch (e) { fail(e); } finally { btn.disabled = false; }
}
// one copy, rendered by the same layout code the printer gets: paper, auto-turn, fit, blank backs
async function printPreview() {
  const o = readForm();
  if (!o.files.length) return toast(t("pick_file"));
  let p;
  try { p = await api("preview", o); } catch (e) { return fail(e); }
  const per = p.duplex ? 2 : 1, sheets = [];
  for (let i = 0; i < p.faces; i += per) sheets.push([i, i + 1].slice(0, Math.min(per, p.faces - i)));
  const bg = document.createElement("div");
  bg.className = "modal-bg";
  bg.innerHTML = `<div class="modal wide"><div class="row" style="justify-content:space-between"><b>${t("preview_t")}</b>
      <span class="dim">${t("preview_info", { s: fmtNum(p.sheets), f: fmtNum(p.faces) })}</span></div>
    <div class="pages pv-pages${p.color ? "" : " mono"}">${sheets.map((s, k) => s.map((i, j) => `
      <div class="pg"><div class="thumb"><img data-pv="${i}" alt=""></div><small>${t("preview_sheet", { n: k + 1 })}${p.duplex ? " · " + t(j ? "preview_back" : "preview_front") : ""}</small></div>`).join("")).join("")}</div>
    <div class="btn-row"><button class="btn" id="pvClose">${t("close")}</button><button class="btn primary" id="pvSend">⎙ ${t("send")}</button></div></div>`;
  $("#modalRoot").appendChild(bg);
  const close = () => { obs.disconnect(); bg.remove(); document.removeEventListener("keydown", key); };
  const key = (e) => { if (e.key === "Escape") close(); };
  document.addEventListener("keydown", key);
  $("#pvClose", bg).onclick = close;
  $("#pvSend", bg).onclick = () => { close(); sendPrint(); };
  bg.addEventListener("mousedown", (e) => { if (e.target === bg) close(); });
  const obs = new IntersectionObserver((ents) => {
    for (const en of ents) {
      if (!en.isIntersecting) continue;
      obs.unobserve(en.target);
      api("preview_img", +en.target.dataset.pv, 300).then((src) => (en.target.src = src)).catch(() => {});
    }
  }, { root: $(".pv-pages", bg), rootMargin: "300px" });
  $$("img[data-pv]", bg).forEach((img) => obs.observe(img));
}
function drawPrinters() {
  const box = $("#prList");
  if (!box) return;
  // OneNote / PDF / XPS / Fax etc. stay folded away so the real printers are easy to find
  const all = S.printers.filter((p) => !p.sim);
  const virt = all.filter((p) => p.conn === "virtual");
  const real = S.showVirtual ? all : all.filter((p) => p.conn !== "virtual");
  box.innerHTML = (real.length ? real.map((p) => `
    <div class="pr-item" data-p="${esc(p.name)}">
      <div class="row"><b>${esc(p.name)} ${p.default ? `<span class="badge info">${t("default_printer")}</span>` : ""}</b>${stateBadge(p)}</div>
      <div class="pr-meta"><span>${t("conn_" + p.conn)}</span><span>${t("driver")}: ${esc(p.driver)}</span><span>${t("port")}: <span class="ltr">${esc(p.port.length > 28 ? p.port.slice(0, 28) + "…" : p.port)}</span></span>
        ${p.jobs ? `<span>${t("queue_n", { n: p.jobs })}</span>` : ""}</div>
      <div class="pr-caps dim" data-caps></div>
      <div class="btn-row" style="margin-top:6px">${p.default ? "" : `<button class="btn sm" data-def>${t("set_default")}</button>`}
        <button class="btn sm" data-test>${t("test_page")}</button><button class="btn sm ghost" data-capsbtn>${t("caps")}</button></div>
    </div>`).join("") : `<div class="empty">${t("no_printers")}</div>`)
    + (virt.length ? `<button class="btn sm ghost" id="prVirt">${t(S.showVirtual ? "virt_hide" : "virt_show", { n: virt.length })}</button>` : "");
  $("#prVirt")?.addEventListener("click", () => { S.showVirtual = !S.showVirtual; drawPrinters(); });
  $$(".pr-item", box).forEach((el) => {
    const name = el.dataset.p;
    $("[data-def]", el)?.addEventListener("click", async () => {
      try { await api("set_default_printer", name); toast(t("default_set"), "ok"); await loadPrinters(true); drawPrinters(); } catch (e) { fail(e); }
    });
    $("[data-test]", el).onclick = () => testPage(name, "gdi");
    $("[data-capsbtn]", el).onclick = async () => {
      const c = $("[data-caps]", el);
      c.textContent = t("working");
      try {
        const k = await api("printer_caps", name);
        c.textContent = `${t("cap_duplex")}: ${k.duplex ? t("yes") : t("no")} · ${t("cap_color")}: ${k.color ? t("yes") : t("no")} · ${k.papers.join(", ") || "—"}`;
      } catch (e) { c.textContent = t(e.code); }
    };
  });
}
async function testPage(printer, engine, askEnable = false) {
  try {
    await api("test_page", printer, engine);
    toast(t("job_sent"), "ok");
    refreshJobs();
    if (askEnable) {
      const label = t("set_engine_" + engine);
      const yes = await modal(t("test_page"), `<p>${t("set_test_q", { l: label })}</p>`,
        [{ label: t("no"), value: false }, { label: t("set_test_yes"), value: true, cls: "primary" }]);
      if (yes) { await setEngine(printer, engine); drawEngine(); }
    }
  } catch (e) { fail(e); }
}
// engine per printer; printers without their own choice use the general one
const engineFor = (name) => (S.settings.engines || {})[name] || "gdi";
const setEngine = (name, engine) => saveSetting({ engines: { ...(S.settings.engines || {}), [name]: engine } }, false);
let engPrinter = null;
function drawEngine() {
  const card = $("#engCard");
  if (!card) return;
  const s = S.settings;
  const real = S.printers.filter((x) => !x.sim && x.conn !== "virtual");
  const p = real.find((x) => x.name === (engPrinter || $("#pPrinter")?.value)) || real.find((x) => x.default) || real[0];
  const cur = p ? engineFor(p.name) : "gdi";
  const sug = p ? (p.suggest ? t("set_suggest", { p: esc(p.name), l: t("set_engine_" + p.suggest) }) : t("set_nosuggest", { p: esc(p.name) })) : "";
  card.innerHTML = `<h3>${t("engine_t")}</h3>
    <label class="field"><span>${t("printer")}</span><select id="ePrinter">${real.map((x) =>
      `<option value="${esc(x.name)}" ${p && x.name === p.name ? "selected" : ""}>${esc(x.name)} — ${t("set_engine_" + engineFor(x.name))}</option>`).join("")}</select></label>
    <label class="field"><span>${t("set_engine")}</span><div class="row"><select id="eEngine">${["gdi", "pcl", "ps", "pdf"].map((k) =>
      `<option value="${k}" ${cur === k ? "selected" : ""}>${t("set_engine_" + k)}</option>`).join("")}</select>
      <button class="btn sm" id="eTest" ${p ? "" : "disabled"}>${t("test_page")}</button></div></label>
    <p class="hint">${t("set_engine_d")}</p>${sug ? `<p class="hint"><b>${sug}</b></p>` : ""}
    <div class="f2" style="margin-top:8px">
      <label class="field"><span>${t("set_chunk")}</span><input type="number" id="eChunk" min="1" max="500" value="${s.chunk}"></label>
      <label class="field"><span>${t("max_dpi")}</span><select id="eDpi">${[300, 600].map((d) => `<option ${+s.max_dpi === d ? "selected" : ""}>${d}</option>`).join("")}</select></label>
    </div><p class="hint">${t("set_chunk_d")} ${t("dpi_hint")}</p>`;
  $("#ePrinter").onchange = (e) => { engPrinter = e.target.value; drawEngine(); };
  $("#eEngine").onchange = async (e) => {
    const eng = e.target.value;
    if (!p) return;
    if (eng === "gdi") { await setEngine(p.name, "gdi").catch(() => {}); drawEngine(); }
    else { e.target.value = cur; testPage(p.name, eng, true); }   // only kept after a good test page
  };
  $("#eTest").onclick = () => p && testPage(p.name, $("#eEngine").value, $("#eEngine").value !== "gdi" && $("#eEngine").value !== cur);
  $("#eChunk").onchange = (e) => { const v = Math.max(1, Math.min(500, parseInt(e.target.value, 10) || 20)); e.target.value = v; saveSetting({ chunk: v }, false); };
  $("#eDpi").onchange = (e) => saveSetting({ max_dpi: +e.target.value }, false);
}

// ---------------------------------------------------------------- jobs
async function refreshJobs() {
  try { S.jobs = await api("jobs"); } catch (e) { return; }
  drawJobs();
}
function drawJobs() {
  const box = $("#jobsBox");
  if (!box) return;
  box.innerHTML = S.jobs.length ? S.jobs.slice(0, 8).map((j) => {
    const live = !["completed", "error", "cancelled"].includes(j.state);
    const pct = j.total ? Math.round((j.done / j.total) * 100) : 0;
    return `<div class="job" data-j="${j.id}">
      <div class="row"><b class="nm">${esc(j.name)}</b>${jobBadge(j.state)}</div>
      ${j.group ? `<div class="job-meta"><span class="badge info">${t("order_lbl", { g: esc(j.group[0]), i: j.group[1], n: j.group[2] })}</span></div>` : ""}
      <div class="job-meta"><span>${esc(printerLabel(j.printer))}</span>${j.engine ? `<span>${t("eng_" + j.engine)}</span>` : ""}
        <span>${j.color ? t("c_color") : t("c_mono")}${j.duplex ? " · " + t("d_two") : ""}</span></div>
      <div class="bar"><i style="width:${pct}%"></i></div>
      <div class="job-meta"><span>${t("jb_sheet", { d: j.done, n: j.total })}</span>${j.parts > 1 ? `<span>${t("jb_part", { p: Math.max(1, j.part), n: j.parts })}</span>` : ""}
        ${live && j.rate ? `<span>${t("jb_rate", { r: j.rate })}</span>` : ""}${live && j.left != null ? `<span>${t("jb_left", { t: fmtDur(j.left) })}</span>` : ""}
        ${j.note ? `<span class="badge warn">${t(j.note)}</span>` : ""}${j.error ? `<span class="badge err">${esc(I18N[j.error] ? t(j.error) : j.error)}</span>` : ""}</div>
      <div class="btn-row" style="margin-top:6px">
        ${live ? (j.state === "paused" ? `<button class="btn sm" data-a="resume">${mi("play")} ${t("jb_resume")}</button>` : `<button class="btn sm" data-a="pause">${mi("pause")} ${t("jb_pause")}</button>`) : ""}
        ${live ? `<button class="btn sm danger" data-a="cancel">${t("jb_cancel")}</button>` : ""}
        ${j.total > 0 ? `<button class="btn sm ghost" data-a="restart">${t("jb_restart")}</button>` : ""}
        ${j.outputs.length ? `<button class="btn sm ghost" data-a="output">${t("jb_output")}</button>` : ""}
        ${live ? "" : `<button class="btn sm" data-a="reprint">${t("jb_reprint")}</button>`}
      </div></div>`;
  }).join("") : `<div class="empty">${t("no_jobs")}</div>`;
  $$(".job", box).forEach((el) => $$("[data-a]", el).forEach((b) => (b.onclick = () => jobAction(+el.dataset.j, b.dataset.a))));
}
async function jobAction(id, act) {
  const job = S.jobs.find((j) => j.id === id);
  try {
    if (act === "output") return void (await api("open_file", job.outputs[job.outputs.length - 1]));
    let sheet = null;
    if (act === "restart") {
      sheet = await modal(t("jb_restart_t"), `<p>${t("jb_restart_d")}</p><label class="field"><span>${t("jb_sheet_no")} (1–${job.total})</span>
        <input type="number" id="rs" min="1" max="${job.total}" value="${Math.min(job.total, job.done + 1)}"></label>`,
        [{ label: t("cancel"), value: null }, { label: t("jb_resume"), cls: "primary", value: (bg) => +$("#rs", bg).value }]);
      if (!sheet) return;
    }
    await api("job_action", id, act, sheet);
    if (act === "reprint") toast(t("job_sent"), "ok");
    refreshJobs();
  } catch (e) { fail(e); }
}

// ---------------------------------------------------------------- calculator
const LINES = ["mono1", "mono2", "color1", "color2", "lamination", "spiral"];
function calcFromSummary() {
  const s = S.lastSummary, c = { mono1: 0, mono2: 0, color1: 0, color2: 0, lamination: 0, spiral: 0, extra: S.calc.extra || 0 };
  if (s) {
    const k = s.color ? "color" : "mono";
    c[k + "1"] = s.one_sided;
    c[k + "2"] = s.two_sided;
  }
  return c;
}
function drawCalc() {
  const card = $("#calcCard");
  if (!card) return;
  const P = S.settings.prices;
  if (S.calcMode === "auto") S.calc = { ...calcFromSummary(), lamination: S.calc.lamination || 0, spiral: S.calc.spiral || 0 };
  const c = S.calc;
  const unit = { mono1: "calc_face", color1: "calc_face" };
  card.innerHTML = `<h3>${mi("calc")} ${t("calc")}<span class="grow"></span>
      <span class="seg"><button data-cm="auto" class="${S.calcMode === "auto" ? "on" : ""}">${t("calc_auto")}</button><button data-cm="manual" class="${S.calcMode === "manual" ? "on" : ""}">${t("calc_manual")}</button></span>
      <button class="btn sm ghost" id="cPrices">${t("calc_prices")}</button></h3>
    ${S.calcMode === "auto" ? `<p class="hint" style="margin-top:0">${S.lastSummary ? t("calc_from", { s: `${t("sheets_n", { n: S.lastSummary.sheets })} · ${S.lastSummary.color ? t("c_color") : t("c_mono")}` }) : t("calc_no_job")}</p>` : ""}
    <div class="calc-lines">${LINES.map((k) => `<span>${t("calc_line_" + k) !== "calc_line_" + k ? t("calc_line_" + k) : t("calc_" + k)} <small class="dim">× ${fmtNum(P[k])}</small></span>
      <input type="number" min="0" data-cl="${k}" value="${c[k] || 0}" ${S.calcMode === "auto" && !["lamination", "spiral"].includes(k) ? "readonly" : ""}>
      <span class="amt" data-amt="${k}"></span>`).join("")}
      <span>${t("calc_extra")}</span><input type="number" data-cl="extra" value="${c.extra || 0}"><span></span></div>
    <div class="calc-total"><span>${t("calc_total")}</span><b id="cTotal"></b><small class="dim" id="cExact"></small><span class="grow"></span>
      <button class="btn sm primary" id="cCopy">${t("calc_copy")}</button><button class="btn sm ghost" id="cReset">${t("calc_reset")}</button></div>`;
  const recompute = () => {
    let sum = 0;
    for (const k of LINES) { const v = (+c[k] || 0) * (+P[k] || 0); sum += v; $(`[data-amt=${k}]`, card).textContent = fmtNum(v); }
    sum += +c.extra || 0;
    const rounded = Math.round(sum / 250) * 250;
    $("#cTotal").textContent = `${fmtNum(rounded)} ${P.currency}`;
    $("#cExact").textContent = rounded !== sum ? `${t("calc_rounded")} · ${t("calc_exact", { v: fmtNum(sum) })}` : t("calc_rounded");
    S.calcTotal = rounded;
  };
  $$("[data-cl]", card).forEach((el) => (el.oninput = () => { c[el.dataset.cl] = +el.value || 0; recompute(); }));
  $$("[data-cm]", card).forEach((b) => (b.onclick = () => { S.calcMode = b.dataset.cm; drawCalc(); }));
  $("#cCopy").onclick = () => api("copy_text", String(S.calcTotal)).then(() => toast(t("calc_copied"), "ok", null, 2000)).catch(fail);
  $("#cReset").onclick = () => { S.calc = {}; S.calcMode = "manual"; drawCalc(); };
  $("#cPrices").onclick = editPrices;
  recompute();
}
async function editPrices() {
  const P = S.settings.prices;
  const body = `<div class="f2">${LINES.map((k) => `<label class="field"><span>${t("pr_" + k)}</span><input type="number" min="0" id="pp_${k}" value="${P[k]}"></label>`).join("")}
    <label class="field"><span>${t("pr_currency")}</span><input type="text" id="pp_currency" value="${esc(P.currency)}"></label></div>`;
  const vals = await modal(t("pr_title"), body, [{ label: t("cancel"), value: null }, {
    label: t("save"), cls: "primary",
    value: (bg) => Object.fromEntries([...LINES.map((k) => [k, Math.max(0, +$(`#pp_${k}`, bg).value || 0)]), ["currency", $("#pp_currency", bg).value.trim() || "د.ع"]]),
  }]);
  if (!vals) return;
  await saveSetting({ prices: vals }).then(() => toast(t("pr_saved"), "ok")).catch(() => {});
  drawCalc();
}

// ---------------------------------------------------------------- live events
async function pollLoop() {
  try {
    const r = await api("poll", S.seq);
    S.seq = r.seq;
    let refresh = false;
    for (const ev of r.events) {
      if (ev.kind === "imported" && ev.source === "mobile") {   // from a phone: it waits in the «الموبايل» tab; chime + notify, don't steal the current tab
        ding();
        await loadFiles();   // refreshes S.mobile and the tab counter
        toast(t("drop_got", { who: esc(ev.file.sender || t("src_mobile")), name: esc(ev.file.name) }), "ok", { label: t("tab_mobile"), fn: () => go("mobile") }, 7000);
        if (S.tab === "mobile") viewMobile();
      } else if (ev.kind === "imported" && ev.source !== "manual" && ev.source !== "tool") {
        toast(t("new_from", { src: srcLabel(ev.source), name: esc(ev.file.name) }), "ok", { label: t("view"), fn: () => { S.current = ev.file.id; go("viewer"); } });
        refresh = true;
      } else if (ev.kind === "dup") toast(t("dup_from", { name: esc(ev.name), old: esc(ev.old) }));
      else if (ev.kind === "converting") toast(t("converting", { name: esc(ev.name) }), "", null, 2500);
      else if (ev.kind === "cleaned") { toast(t("cleaned_n", { n: ev.n })); refresh = true; }
      else if (ev.kind === "open") {   // «فتح بـ CopyPro» from Windows: show it in the viewer
        await loadFiles();
        S.current = ev.file.id;
        toast(t("opened_from_win", { name: esc(ev.file.name) }), "ok");
        go("files");
      }
      else if (ev.kind === "deleted") {   // printed a minute ago: removed by «حذف المطبوع تلقائياً»
        await loadFiles();
        if (S.tab === "files") { drawRows(); drawViewer(); }
      }
      else if (ev.kind === "printed") {   // a job finished: its files lose «جديد»
        for (const f of S.files) if (ev.ids.includes(f.id)) f.printed = Date.now() / 1000;
        drawNewCount();
        if (S.tab === "files") drawRows();
      }
      else if (ev.kind === "error") toast(`${esc(ev.name)}: ${t(ev.code)}`, "err");
    }
    if (refresh) {
      await loadFiles();
      if (S.tab === "files") drawFileList();
    }
    if (S.tab === "print" && (S.jobs.some((j) => !["completed", "error", "cancelled"].includes(j.state)) || !S.jobs.length)) refreshJobs();
    // status bar and the Print tab's counter: every ~1 s while something prints, else every ~6 s
    const printing = (S.jobs || []).some((j) => !["completed", "error", "cancelled"].includes(j.state));
    if (printing || ++S.statusTick % 5 === 0) refreshStatus();
  } catch (e) { /* backend busy; next tick */ }
  setTimeout(pollLoop, 1200);
}

// ---------------------------------------------------------------- boot
async function boot() {
  try {
    const init = await api("init");
    S.settings = init.settings;
    S.version = init.version;
    S.home = init.home;
    S.noPrinters = init.no_printers;
    S.office = init.office;
    LANG = S.settings.lang || "ar";
  } catch (e) { fail(e); }
  applyLang();
  $$("#tabs button").forEach((b) => (b.onclick = () => go(b.dataset.tab)));
  $("#setBtn").onclick = openSettings;
  resizable($(".side"), { prop: "--w-side", edge: "end", min: 150, max: 320, keep: () => $("#view"), keepMin: 640 });
  $("#drawerBg").onclick = closeSettings;
  $("#dropBtn").onclick = openDrop;
  $("#addBtn").onclick = importDialog;
  // side-bar search filters the Files list from any tab
  $("#gq").oninput = (e) => {
    S.q = e.target.value;
    if (S.tab !== "files") go("files"); else drawRows();
  };
  go("files");   // the workspace (files, preview, quick print) is where the day starts
  loadPrinters().then(refreshStatus).catch(() => {}).then(() => { if (!S.settings.setup_done) firstRunWizard(); });
  setTimeout(checkUpdate, 15000);                 // after start-up work, not during it
  setInterval(checkUpdate, 6 * 3600 * 1000);
  pollLoop();
}
if (window.pywebview?.api) boot();
else window.addEventListener("pywebviewready", boot, { once: true });
