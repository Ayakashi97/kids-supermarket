// Maven Central turns GitHub's computers away when it is busy (429), so Google's copy of it is asked first
pluginManagement {
    repositories { google(); maven("https://maven-central.storage-download.googleapis.com/maven2/"); mavenCentral() }
}
dependencyResolutionManagement {
    repositories { google(); maven("https://maven-central.storage-download.googleapis.com/maven2/"); mavenCentral() }
}
rootProject.name = "Kinder-Supermarkt"
include(":app")
