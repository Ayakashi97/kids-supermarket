import java.util.Properties

plugins { id("com.android.application") }

// Next to the project on the computer that builds releases, never in git. See docs/android.md
val signingFolder = rootProject.file("../../android-signatur")
val signing = signingFolder.resolve("keystore.properties").takeIf { it.exists() }
    ?.let { file -> Properties().apply { file.inputStream().use(::load) } }

android {
    namespace = "de.kindersupermarkt.app"
    compileSdk = 36

    defaultConfig {
        applicationId = "de.kindersupermarkt.app"
        minSdk = 26
        targetSdk = 36
        versionCode = 1
        versionName = "1.0"
    }
    signingConfigs {
        if (signing != null) create("release") {
            storeFile = signingFolder.resolve(signing.getProperty("file"))
            storePassword = signing.getProperty("password")
            keyAlias = signing.getProperty("alias")
            keyPassword = signing.getProperty("password")
        }
    }
    buildTypes {
        release {
            isMinifyEnabled = true
            proguardFiles(getDefaultProguardFile("proguard-android-optimize.txt"))
            signingConfig = signingConfigs.findByName("release")
        }
    }
    buildFeatures { buildConfig = true }
}

dependencies { testImplementation("junit:junit:4.13.2") }
