plugins {
    id("com.android.application")
    id("org.jetbrains.kotlin.android")
}

android {
    namespace = "com.web2apk.maker"
    compileSdk = 34

    defaultConfig {
        applicationId = "com.web2apk.maker"
        minSdk = 24
        targetSdk = 34
        versionCode = 1
        versionName = "1.0"
    }

    buildTypes {
        release {
            isMinifyEnabled = false
            signingConfig = signingConfigs.getByName("debug")
        }
    }

    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }

    kotlinOptions {
        jvmTarget = "17"
    }

    buildFeatures {
        viewBinding = true
    }
}

dependencies {
    implementation("androidx.appcompat:appcompat:1.7.0")
    implementation("androidx.core:core-ktx:1.13.1")
    implementation("com.google.android.material:material:1.12.0")
    implementation("androidx.constraintlayout:constraintlayout:2.1.4")
    implementation("com.android.tools.build:apksig:8.5.2")

    testImplementation("junit:junit:4.13.2")
    testImplementation("org.json:json:20240303")
}

tasks.register<Copy>("copyTemplateApk") {
    dependsOn(":template:assembleRelease")
    from(layout.projectDirectory.dir("../template/build/outputs/apk/release"))
    include("template-release.apk")
    into(layout.projectDirectory.dir("src/main/assets"))
    rename { "webapp_template.apk" }
}

tasks.named("preBuild") {
    dependsOn("copyTemplateApk")
}
