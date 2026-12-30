plugins { id("com.android.application") }

val thistle = rootProject.file("../VERSION").readText().trim()
val parts = thistle.split(".").map(String::toInt)
val bundled = layout.buildDirectory.dir("thistle-assets")

// the same extensions as the desktop browser
val extensions = tasks.register<Sync>("extensions") {
    from(rootProject.file("../extension")) { into("thistle") }
    from(rootProject.file("../weather")) { into("weather") }
    into(bundled)
}

android {
    namespace = "xyz.etworks.thistle"
    compileSdk { version = release(37) { minorApiLevel = 2 } } // what the current GeckoView asks for
    defaultConfig {
        applicationId = "xyz.etworks.thistle"
        minSdk = 26
        targetSdk = 36
        versionCode = parts[0] * 10000 + parts[1] * 100 + parts.getOrElse(2) { 0 }
        versionName = thistle
    }
    splits { abi { isEnable = true; reset(); include("arm64-v8a", "x86_64"); isUniversalApk = false } }
    compileOptions { sourceCompatibility = JavaVersion.VERSION_17; targetCompatibility = JavaVersion.VERSION_17 }
    sourceSets.getByName("main").assets.directories.add(bundled.get().asFile.path)
    val store = System.getenv("ANDROID_KEYSTORE")
    if (store != null) signingConfigs.create("release") {
        storeFile = file(store)
        storePassword = System.getenv("ANDROID_KEYSTORE_PASSWORD")
        keyAlias = System.getenv("ANDROID_KEY_ALIAS")
        keyPassword = System.getenv("ANDROID_KEYSTORE_PASSWORD")
    }
    buildTypes { release { isMinifyEnabled = false; signingConfig = signingConfigs.getByName(if (store != null) "release" else "debug") } }
    packaging { jniLibs { useLegacyPackaging = true } }
}
tasks.configureEach { if ((name.startsWith("merge") && name.endsWith("Assets")) || name.contains("lint", ignoreCase = true)) dependsOn(extensions) }

dependencies { implementation("org.mozilla.geckoview:geckoview:[162.0,)") } // the newest release: security fixes come with every build
