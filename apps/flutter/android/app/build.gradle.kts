import java.util.Base64

plugins {
    id("com.android.application")
    id("kotlin-android")
    // The Flutter Gradle Plugin must be applied after the Android and Kotlin Gradle plugins.
    id("dev.flutter.flutter-gradle-plugin")
}

val dartDefines = providers.gradleProperty("dart-defines").orNull.orEmpty()
    .split(",")
    .filter { it.isNotEmpty() }
    .map { String(Base64.getDecoder().decode(it), Charsets.UTF_8) }
    .associate { it.substringBefore("=") to it.substringAfter("=") }
val sparkStaging = dartDefines["EAZY_ENV"] == "staging" &&
    dartDefines["EAZY_SPARK_LOCAL"] == "true"

android {
    namespace = "my.eazy.fyp2.eazy"
    compileSdk = flutter.compileSdkVersion
    ndkVersion = flutter.ndkVersion

    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }

    kotlinOptions {
        jvmTarget = JavaVersion.VERSION_17.toString()
    }

    defaultConfig {
        // TODO: Specify your own unique Application ID (https://developer.android.com/studio/build/application-id.html).
        applicationId = "my.eazy.fyp2.eazy"
        // You can update the following values to match your application needs.
        // For more information, see: https://flutter.dev/to/review-gradle-config.
        minSdk = flutter.minSdkVersion
        targetSdk = flutter.targetSdkVersion
        versionCode = flutter.versionCode
        versionName = flutter.versionName
        // FirebaseInitProvider needs public native Firebase options for
        // background FCM. Never initialize a cloud app in an emulator build.
        if (sparkStaging) {
            require(dartDefines["FIREBASE_PROJECT_ID"] == "eazy-staging-4aca4")
            require(dartDefines["FIREBASE_MESSAGING_SENDER_ID"] == "390756881677")
            require(dartDefines["FIREBASE_APP_ID"]?.startsWith("1:390756881677:android:") == true)
            resValue("string", "google_app_id", dartDefines.getValue("FIREBASE_APP_ID"))
            resValue("string", "google_api_key", dartDefines.getValue("FIREBASE_API_KEY"))
            resValue("string", "gcm_defaultSenderId", dartDefines.getValue("FIREBASE_MESSAGING_SENDER_ID"))
            resValue("string", "project_id", dartDefines.getValue("FIREBASE_PROJECT_ID"))
        }
    }

    buildTypes {
        release {
            // TODO: Add your own signing config for the release build.
            // Signing with the debug keys for now, so `flutter run --release` works.
            signingConfig = signingConfigs.getByName("debug")
        }
    }
}

flutter {
    source = "../.."
}
