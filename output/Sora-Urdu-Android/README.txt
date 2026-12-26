Sora Urdu 2.102 for Android    اردو

This optional XML family is for apps that use static weights. For adjustable
weights on Android 8.0 and later, use the standard Sora Urdu variable fonts.

Copy res/font into the app's src/main/res directory. Use the family
in a standard TextView on Android 8.0 and later.

<TextView
    android:layout_width="match_parent"
    android:layout_height="wrap_content"
    android:fontFamily="@font/sora_urdu"
    android:textSize="24sp"
    android:text="اُردُو کی کِتاب" />

Set android:textStyle to bold, italic or bold|italic as needed.
For a specific weight on any supported version, select the file directly,
for example @font/sora_urdu_thin or @font/sora_urdu_semibold_italic.
To ship just one weight, copy only its TTF and reference it directly.

These static fonts include the Urdu line metrics, joins and vowel positions
for each weight. No layout helper, extra padding or variation settings
are needed. A fixed-height view can still crop text at larger font sizes.
Keep OFL.txt with the fonts when distributing your app.
