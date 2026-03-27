import SwiftUI

// Uygulamanın ana iskeleti. Hangi ekranda olduğumuzu currentScreen state'i ile kontrol ediyorum.
struct ContentView: View {
    @State private var currentScreen: String = "welcome"
    @State private var userRole: String = "guest"
    @State private var selectedCoinForAnalysis: CoinSearchResult? = nil

    var body: some View {
        ZStack {
            Color(red: 0.05, green: 0.05, blue: 0.1).edgesIgnoringSafeArea(.all)

            if currentScreen == "welcome" {
                WelcomeScreen(currentScreen: $currentScreen, userRole: $userRole).transition(.asymmetric(insertion: .opacity, removal: .move(edge: .leading)))
            } else if currentScreen == "login" {
                LoginScreen(currentScreen: $currentScreen, userRole: $userRole).transition(.move(edge: .trailing))
            } else if currentScreen == "signup" {
                SignUpScreen(currentScreen: $currentScreen).transition(.move(edge: .trailing))
            } else if currentScreen == "dashboard" {
                MarketDashboardView(userRole: $userRole, currentScreen: $currentScreen, selectedCoin: $selectedCoinForAnalysis).transition(.move(edge: .trailing))
            } else if currentScreen == "profile" {
                ProfileScreen(currentScreen: $currentScreen, userRole: $userRole).transition(.move(edge: .trailing))
            } else if currentScreen == "history" {
                HistoryScreen(currentScreen: $currentScreen).transition(.move(edge: .trailing))
            } else if currentScreen == "analysis" {
                if let coin = selectedCoinForAnalysis {
                    AnalysisScreen(currentScreen: $currentScreen, coin: coin).transition(.move(edge: .trailing))
                }
            }
        }
        .preferredColorScheme(.dark)
    }
}

// MARK: - 1. Karşılama Ekranı (Kullanıcının uygulamayı ilk açtığında gördüğü yer)
struct WelcomeScreen: View {
    @Binding var currentScreen: String
    @Binding var userRole: String

    var body: some View {
        VStack(spacing: 25) {
            Spacer()
            Image(systemName: "chart.xyaxis.line").font(.system(size: 80)).foregroundColor(.green).padding(.bottom, 5)
            Text("CoinPredictor AI").font(.system(size: 36, weight: .heavy, design: .rounded)).foregroundColor(.white)
            Text("Bu uygulamayı kullanarak yatırımlarınızı yönlendirebilir, yapay zeka aracılığıyla kripto paraların gelecek fiyat tahminlerini analiz ederek stratejik ve güvenilir kararlar alabilirsiniz.")
                .font(.callout).foregroundColor(.gray).multilineTextAlignment(.center).lineSpacing(6).padding(.horizontal, 35)
            Spacer()
            Button(action: {
                userRole = "guest"
                withAnimation(.spring()) { currentScreen = "dashboard" }
            }) {
                HStack { Text("Piyasaları Keşfet").font(.headline); Image(systemName: "arrow.right") }
                .frame(maxWidth: .infinity).padding().background(Color.green).foregroundColor(.black).cornerRadius(15)
            }.padding(.horizontal, 30)
            
            HStack(spacing: 20) {
                Button("Giriş Yap") { withAnimation(.spring()) { currentScreen = "login" } }
                .font(.subheadline.bold()).foregroundColor(.white).frame(maxWidth: .infinity).padding().background(Color.white.opacity(0.1)).cornerRadius(10)
                Button("Kayıt Ol") { withAnimation(.spring()) { currentScreen = "signup" } }
                .font(.subheadline.bold()).foregroundColor(.white).frame(maxWidth: .infinity).padding().background(Color.white.opacity(0.1)).cornerRadius(10)
            }.padding(.horizontal, 30).padding(.bottom, 50)
        }
    }
}

// MARK: - 2. Giriş Yap Ekranı (Backend'e bağlanıp kullanıcıyı doğruladığım kısım)
struct LoginScreen: View {
    @Binding var currentScreen: String; @Binding var userRole: String
    @State private var email = ""; @State private var password = ""; @State private var errorMessage = ""

    var body: some View {
        VStack(spacing: 20) {
            HStack { Button(action: { withAnimation { currentScreen = "welcome" } }) { HStack { Image(systemName: "chevron.left"); Text("Geri") }.foregroundColor(.gray) }; Spacer() }.padding(.top, 20)
            Spacer()
            Text("Giriş Yap").font(.largeTitle.bold()).foregroundColor(.white)
            if !errorMessage.isEmpty { Text(errorMessage).foregroundColor(.red).font(.footnote) }
            TextField("E-posta adresiniz", text: $email).textFieldStyle(PlainTextFieldStyle()).padding().background(Color.white.opacity(0.1)).cornerRadius(10).foregroundColor(.white).autocapitalization(.none)
            SecureField("Şifreniz", text: $password).textFieldStyle(PlainTextFieldStyle()).padding().background(Color.white.opacity(0.1)).cornerRadius(10).foregroundColor(.white)
            Button(action: loginUser) { Text("Giriş Yap").frame(maxWidth: .infinity).padding().background(Color.green).foregroundColor(.black).font(.headline).cornerRadius(10) }.padding(.top, 10)
            Spacer(); Spacer()
        }.padding(.horizontal, 30)
    }
    
    func loginUser() {
        guard let url = URL(string: "http://127.0.0.1:8000/login") else { return }
        var request = URLRequest(url: url); request.httpMethod = "POST"; request.setValue("application/json", forHTTPHeaderField: "Content-Type")
        request.httpBody = try? JSONEncoder().encode(["email": email, "password": password])
        
        URLSession.shared.dataTask(with: request) { data, response, error in
            if let data = data, let result = try? JSONDecoder().decode([String: String].self, from: data) {
                DispatchQueue.main.async {
                    if let errorMsg = result["detail"] { self.errorMessage = errorMsg }
                    else if let role = result["role"] { self.userRole = role; withAnimation { self.currentScreen = "dashboard" } }
                }
            } else { DispatchQueue.main.async { self.errorMessage = "Sunucuya bağlanılamadı." } }
        }.resume()
    }
}

// MARK: - 3. Kayıt Ol Ekranı (Kullanıcılardan sorumluluk reddi onayı aldığım yer)
struct SignUpScreen: View {
    @Binding var currentScreen: String
    @State private var fullname = ""; @State private var email = ""; @State private var password = ""; @State private var message = ""; @State private var isAgreedToTerms = false

    var body: some View {
        VStack(spacing: 20) {
            HStack { Button(action: { withAnimation { currentScreen = "welcome" } }) { HStack { Image(systemName: "chevron.left"); Text("Geri") }.foregroundColor(.gray) }; Spacer() }.padding(.top, 20)
            Spacer()
            Text("Hesap Oluştur").font(.largeTitle.bold()).foregroundColor(.white)
            if !message.isEmpty { Text(message).foregroundColor(message.contains("başarılı") ? .green : .red).font(.footnote) }
            TextField("Adınız Soyadınız", text: $fullname).padding().background(Color.white.opacity(0.1)).cornerRadius(10).foregroundColor(.white)
            TextField("E-posta adresiniz", text: $email).padding().background(Color.white.opacity(0.1)).cornerRadius(10).foregroundColor(.white).autocapitalization(.none)
            SecureField("Şifreniz", text: $password).padding().background(Color.white.opacity(0.1)).cornerRadius(10).foregroundColor(.white)
            Button(action: { isAgreedToTerms.toggle() }) {
                HStack(alignment: .top, spacing: 12) {
                    Image(systemName: isAgreedToTerms ? "checkmark.square.fill" : "square").foregroundColor(isAgreedToTerms ? .green : .gray).font(.title3).padding(.top, 2)
                    Text("Yatırımlarınızdan biz sorumlu değiliz. Buradaki yapay zekanın analiz ederek size sunduğu bilgiler %100 doğrulukta değildir. Biz size yatırımlarınızda yardımcı olması amacıyla bu analizi sunuyoruz, kesin yatırım kararı tamamen size aittir.")
                        .font(.caption2).foregroundColor(.gray).multilineTextAlignment(.leading)
                }
            }.buttonStyle(PlainButtonStyle()).padding(.top, 5)
            Button(action: registerUser) { Text("Kayıt Ol").frame(maxWidth: .infinity).padding().background(isAgreedToTerms ? Color.green : Color.gray).foregroundColor(isAgreedToTerms ? .black : .white).font(.headline).cornerRadius(10) }.disabled(!isAgreedToTerms).padding(.top, 10)
            Spacer(); Spacer()
        }.padding(.horizontal, 30)
    }
    
    func registerUser() {
        guard let url = URL(string: "http://127.0.0.1:8000/register") else { return }
        var request = URLRequest(url: url); request.httpMethod = "POST"; request.setValue("application/json", forHTTPHeaderField: "Content-Type")
        request.httpBody = try? JSONEncoder().encode(["fullname": fullname, "email": email, "password": password])
        
        URLSession.shared.dataTask(with: request) { data, response, error in
            if let data = data, let result = try? JSONDecoder().decode([String: String].self, from: data) {
                DispatchQueue.main.async {
                    if let errorMsg = result["detail"] { self.message = errorMsg }
                    else { self.message = "Kayıt başarılı! Giriş yapabilirsiniz."; DispatchQueue.main.asyncAfter(deadline: .now() + 2) { withAnimation { self.currentScreen = "login" } } }
                }
            } else { DispatchQueue.main.async { self.message = "Sunucuya bağlanılamadı." } }
        }.resume()
    }
}

// MARK: - 4. Ana Dashboard (Anlık piyasa verilerini ve abonelik planlarını gösterdiğim ana ekran)
struct MarketDashboardView: View {
    @Binding var userRole: String; @Binding var currentScreen: String; @Binding var selectedCoin: CoinSearchResult?
    @State private var coins: [CoinModel] = []; @State private var isLoading = true; @State private var errorMessage: String? = nil
    @State private var searchText = ""; @State private var searchResults: [CoinSearchResult] = []; @State private var isSearching = false

    let popularSymbols = ["BTC", "ETH", "BNB", "SOL", "XRP"]

    var body: some View {
        NavigationView {
            ScrollView {
                VStack(alignment: .leading, spacing: 25) {
                    HStack {
                        Spacer()
                        Button(action: { if userRole == "guest" { withAnimation(.spring()) { currentScreen = "welcome" } } else { withAnimation(.spring()) { currentScreen = "profile" } } }) {
                            Image(systemName: userRole == "guest" ? "person.crop.circle.badge.exclamationmark" : "person.crop.circle.fill").font(.system(size: 32)).foregroundColor(userRole == "guest" ? .gray : .green)
                        }
                    }.padding(.horizontal).padding(.top, 10)
                    
                    HStack {
                        Image(systemName: "magnifyingglass").foregroundColor(.gray)
                        TextField("Analiz edilecek altcoini arayın...", text: $searchText).foregroundColor(.white).onChange(of: searchText) { newValue in searchCoins(query: newValue) }
                        if !searchText.isEmpty { Button(action: { searchText = ""; searchResults = [] }) { Image(systemName: "xmark.circle.fill").foregroundColor(.gray) } }
                    }.padding().background(Color.white.opacity(0.1)).cornerRadius(15).padding(.horizontal)
                    
                    if !searchText.isEmpty {
                        Text("Arama Sonuçları").font(.title2.bold()).foregroundColor(.white).padding(.horizontal)
                        if isSearching { ProgressView("Kripto Evreni Taranıyor...").foregroundColor(.gray).frame(maxWidth: .infinity).padding(.vertical, 20) } 
                        else if searchResults.isEmpty { Text("Aradığınız coin bulunamadı.").foregroundColor(.gray).frame(maxWidth: .infinity).padding(.vertical, 20) } 
                        else { ForEach(searchResults) { result in SearchResultRowView(result: result, action: { selectedCoin = result; withAnimation { currentScreen = "analysis" } }) } }
                    } else {
                        HStack { Text("Popüler Coinler").font(.title2.bold()).foregroundColor(.white); Spacer(); Button(action: { fetchMarketData() }) { Image(systemName: "arrow.clockwise").font(.body).foregroundColor(.green) } }.padding(.horizontal)
                        
                        if isLoading { ProgressView("Fiyatlar güncelleniyor...").foregroundColor(.gray).frame(maxWidth: .infinity).padding(.vertical, 20) } 
                        else if let error = errorMessage { Text(error).foregroundColor(.orange).multilineTextAlignment(.center).frame(maxWidth: .infinity).padding(.horizontal) } 
                        else { let filteredCoins = coins.filter { popularSymbols.contains($0.symbol) }; ForEach(filteredCoins) { coin in CoinRowView(coin: coin, userRole: userRole) } }
                        
                        Divider().background(Color.gray.opacity(0.5)).padding(.vertical, 10)
                        
                        Text("Abonelik Planları").font(.title2.bold()).foregroundColor(.white).padding(.horizontal)
                        PlanCardView(title: "Free", price: "Ücretsiz", color: .gray, features: ["3 adet - 1 hafta sonrasi icin analiz"])
                        PlanCardView(title: "Pro", price: "$20 / ay", color: .blue, features: ["17 adet - 1 hafta sonrası", "8 adet - 1 ay sonrası analiz"])
                        PlanCardView(title: "Professional", price: "$50 / ay", color: .orange, features: ["40 adet - 1 hafta sonrası", "30 adet - 1 ay sonrası", "20 adet sınırsız analiz"])
                    }
                    Spacer(minLength: 40)
                }
            }.background(Color(red: 0.05, green: 0.05, blue: 0.1).edgesIgnoringSafeArea(.all)).navigationBarHidden(true).onAppear { fetchMarketData() }
        }
    }
    
    func fetchMarketData() {
        isLoading = true; errorMessage = nil
        guard let url = URL(string: "http://127.0.0.1:8000/piyasa") else { return }
        URLSession.shared.dataTask(with: url) { data, response, error in
            if error != nil { DispatchQueue.main.async { self.isLoading = false; self.errorMessage = "Bağlantı hatası." }; return }
            if let data = data { if let decodedResponse = try? JSONDecoder().decode([CoinModel].self, from: data) { DispatchQueue.main.async { self.coins = decodedResponse; self.isLoading = false }; return } }
            DispatchQueue.main.async { self.isLoading = false; self.errorMessage = "Veri alınamadı." }
        }.resume()
    }
    
    func searchCoins(query: String) {
        if query.count < 2 { searchResults = []; return }
        isSearching = true
        let encodedQuery = query.addingPercentEncoding(withAllowedCharacters: .urlQueryAllowed) ?? ""
        guard let url = URL(string: "https://api.coingecko.com/api/v3/search?query=\(encodedQuery)") else { return }
        URLSession.shared.dataTask(with: url) { data, response, error in
            if let data = data, let result = try? JSONDecoder().decode(SearchResponse.self, from: data) { DispatchQueue.main.async { self.searchResults = result.coins; self.isSearching = false } } 
            else { DispatchQueue.main.async { self.isSearching = false } }
        }.resume()
    }
}

// MARK: - 5. Yapay Zeka Analiz Ekranı (Projenin kalbi. Eğittiğim Python modeli ve haber akışını birleştirip sonucu gösterdiğim yer)
struct AnalysisScreen: View {
    @Binding var currentScreen: String
    let coin: CoinSearchResult
    
    @State private var newsList: [AIDataItem] = []
    @State private var techData: TechnicalData? = nil
    @State private var llmReport: LLMReport? = nil
    @State private var isDataLoading = true
    @State private var errorMessage: String? = nil
    
    @Environment(\.openURL) var openURL
    
    func formatPrice(_ price: Double) -> String {
        let formatter = NumberFormatter()
        formatter.numberStyle = .decimal
        formatter.maximumFractionDigits = 10
        formatter.minimumFractionDigits = 2
        formatter.decimalSeparator = "."
        formatter.groupingSeparator = ","
        
        if let formattedString = formatter.string(from: NSNumber(value: price)) {
            return "$\(formattedString)"
        }
        return "$0.00"
    }
    
    var body: some View {
        ScrollView {
            VStack(alignment: .leading, spacing: 20) {
                HStack {
                    Button(action: { withAnimation { currentScreen = "dashboard" } }) { HStack { Image(systemName: "chevron.left"); Text("Geri Dön") }.foregroundColor(.gray) }
                    Spacer()
                }.padding(.top, 20).padding(.horizontal, 20)
                
                HStack {
                    Circle().frame(width: 50, height: 50).foregroundColor(.blue.opacity(0.3)).overlay(Text(coin.symbol.prefix(1).uppercased()).font(.title2.bold()).foregroundColor(.white))
                    VStack(alignment: .leading) { Text("\(coin.name) Kapsamlı Analizi").font(.title.bold()).foregroundColor(.white); Text(coin.symbol.uppercased()).font(.subheadline).foregroundColor(.gray) }
                    Spacer()
                }.padding(.horizontal, 20)
                
                Divider().background(Color.gray.opacity(0.3)).padding(.horizontal, 20)
                
                if isDataLoading { ProgressView("80+ indikatör ve 30 günlük haberler analiz ediliyor...").foregroundColor(.gray).frame(maxWidth: .infinity).padding(.vertical, 40) } 
                else if let error = errorMessage {
                    VStack(spacing: 15) {
                        Image(systemName: "exclamationmark.triangle.fill").font(.largeTitle).foregroundColor(.orange)
                        Text("Analiz Duraklatıldı").font(.title3.bold()).foregroundColor(.white)
                        Text(error).font(.callout).foregroundColor(.gray).multilineTextAlignment(.center)
                        Button(action: { fetchDeepAnalysisData() }) { Text("Tekrar Dene").font(.headline).padding().frame(maxWidth: .infinity).background(Color.orange.opacity(0.2)).foregroundColor(.orange).cornerRadius(10) }
                    }.padding().background(Color.white.opacity(0.05)).cornerRadius(15).padding(.horizontal, 20)
                } else {
                    if let tech = techData {
                        VStack(alignment: .leading, spacing: 10) {
                            HStack { Text("Anlık Fiyat:").font(.headline).foregroundColor(.gray); Spacer(); Text(formatPrice(tech.guncel_fiyat)).font(.title2.bold()).foregroundColor(.white) }
                            Divider().background(Color.gray.opacity(0.3))
                            HStack { Text("Teknik Güç Skoru:").font(.headline).foregroundColor(.gray); Spacer(); Text(tech.genel_durum).font(.headline.bold()).foregroundColor(tech.genel_durum.contains("🔴") ? .red : (tech.genel_durum.contains("🟢") ? .green : .white)) }
                            Text(tech.ozet_metin).font(.caption).foregroundColor(.gray).padding(.top, 5)
                        }.padding().background(Color.white.opacity(0.05)).cornerRadius(15).padding(.horizontal, 20)
                    }
                    
                    if let rapor = llmReport {
                        Text("Yapay Zeka Kararı").font(.title2.bold()).foregroundColor(.white).padding(.horizontal, 20).padding(.top, 10)
                        VStack(alignment: .leading, spacing: 15) {
                            HStack { Text("Gelecek Projeksiyonu").font(.headline).foregroundColor(.white); Spacer(); Text("Doğruluk: \(rapor.dogruluk_orani)").font(.caption.bold()).foregroundColor(.purple).padding(5).background(Color.purple.opacity(0.1)).cornerRadius(5) }
                            Divider().background(Color.gray.opacity(0.3))
                            HStack(spacing: 20) {
                                VStack(alignment: .leading) { Text("Gelecek Tahmini").font(.caption).foregroundColor(.gray); Text(rapor.gelecek_tahmini).font(.subheadline.bold()).foregroundColor(.green) }
                                Spacer()
                                VStack(alignment: .trailing) { Text("Riskli Bölge").font(.caption).foregroundColor(.gray); Text(rapor.riskli_bolge).font(.subheadline.bold()).foregroundColor(.red) }
                            }
                            VStack(alignment: .leading, spacing: 10) { LLMRow(title: "Mevcut Durum Analizi", content: rapor.mevcut_durum); LLMRow(title: "Temel ve Teknik Özet", content: rapor.teknik_ozet) }
                        }.padding().background(Color(red: 0.1, green: 0.1, blue: 0.15)).cornerRadius(15).overlay(RoundedRectangle(cornerRadius: 15).stroke(Color.purple.opacity(0.3), lineWidth: 1)).padding(.horizontal, 20)
                    }
                    
                    HStack { Image(systemName: "newspaper.fill").foregroundColor(.blue); Text("Temel Analiz (Son 30 Gün)").font(.title3.bold()).foregroundColor(.white) }.padding(.horizontal, 20).padding(.top, 20)
                    if newsList.isEmpty { Text("Son 30 günde bu coine ait doğrudan bir haber akışı bulunamadı. Yapay Zeka sadece teknik analiz ile karar verdi.").font(.subheadline).foregroundColor(.gray).padding(.horizontal, 20).padding(.vertical, 10) } 
                    else {
                        VStack(spacing: 15) {
                            ForEach(newsList, id: \.baslik) { news in
                                Button(action: { if let urlString = news.url, let url = URL(string: urlString) { openURL(url) } }) {
                                    VStack(alignment: .leading, spacing: 8) {
                                        Text(news.baslik).font(.headline).foregroundColor(.white).lineLimit(2).multilineTextAlignment(.leading)
                                        Text(news.icerik).font(.caption).foregroundColor(.gray).lineLimit(3).multilineTextAlignment(.leading)
                                        HStack { Text("Kaynak: \(news.kaynak)").font(.caption2).foregroundColor(.blue); Spacer(); Image(systemName: "arrow.up.right.square").font(.caption).foregroundColor(.gray) }
                                    }.padding().frame(maxWidth: .infinity, alignment: .leading).background(Color.white.opacity(0.05)).cornerRadius(10)
                                }.buttonStyle(PlainButtonStyle())
                            }
                        }.padding(.horizontal, 20)
                    }
                }
                Spacer(minLength: 40)
            }
        }.background(Color(red: 0.05, green: 0.05, blue: 0.1).edgesIgnoringSafeArea(.all)).onAppear { fetchDeepAnalysisData() }
    }
    
    func fetchDeepAnalysisData() {
        isDataLoading = true; errorMessage = nil
        let encodedSymbol = coin.symbol.addingPercentEncoding(withAllowedCharacters: .urlQueryAllowed) ?? ""; let encodedName = coin.name.addingPercentEncoding(withAllowedCharacters: .urlQueryAllowed) ?? ""
        guard let url = URL(string: "http://127.0.0.1:8000/analiz-verisi-topla?sembol=\(encodedSymbol)&isim=\(encodedName)") else { return }
        URLSession.shared.dataTask(with: url) { data, response, error in
            if let data = data {
                if let errorResponse = try? JSONDecoder().decode(ErrorResponse.self, from: data) { DispatchQueue.main.async { self.errorMessage = errorResponse.detail; self.isDataLoading = false }; return }
                if let decodedResponse = try? JSONDecoder().decode(AIAnalysisResponse.self, from: data) { DispatchQueue.main.async { self.techData = decodedResponse.teknik_analiz; self.newsList = decodedResponse.haberler; self.llmReport = decodedResponse.llm_raporu; self.isDataLoading = false }; return }
            }
            DispatchQueue.main.async { self.errorMessage = "Sunucu hatası veya veri ayrıştırılamadı."; self.isDataLoading = false }
        }.resume()
    }
}

struct LLMRow: View {
    let title: String; let content: String
    var body: some View { VStack(alignment: .leading, spacing: 4) { Text(title).font(.caption.bold()).foregroundColor(.blue); Text(content).font(.footnote).foregroundColor(.gray).lineSpacing(3) }.padding(.top, 5) }
}

struct ErrorResponse: Codable { let detail: String }
struct AIAnalysisResponse: Codable { let haberler: [AIDataItem]; let teknik_analiz: TechnicalData?; let llm_raporu: LLMReport? }
struct AIDataItem: Codable { let baslik: String; let icerik: String; let kaynak: String; let url: String? }
struct TechnicalData: Codable { let guncel_fiyat: Double; let guc_skoru: Int; let genel_durum: String; let ozet_metin: String }
struct LLMReport: Codable { let mevcut_durum: String; let teknik_ozet: String; let gelecek_tahmini: String; let riskli_bolge: String; let dogruluk_orani: String }

// MARK: - 6. Profil Ekranı (Kullanıcının abonelik seviyesini ve kalan analiz haklarını gösterdiğim bölüm)
struct ProfileScreen: View {
    @Binding var currentScreen: String; @Binding var userRole: String
    var body: some View {
        VStack(spacing: 30) {
            HStack { Button(action: { withAnimation { currentScreen = "dashboard" } }) { HStack { Image(systemName: "chevron.left"); Text("Ana Sayfa") }.foregroundColor(.gray) }; Spacer() }.padding(.top, 20).padding(.horizontal, 30)
            VStack(spacing: 15) {
                Image(systemName: "person.circle.fill").font(.system(size: 100)).foregroundColor(.green).padding(.bottom, 10)
                Text("Shahin Bairamovi").font(.title.bold()).foregroundColor(.white)
                Text("Abonelik Türü: PRO PLAN").font(.subheadline.bold()).padding(.horizontal, 15).padding(.vertical, 8).background(Color.blue.opacity(0.2)).foregroundColor(.blue).cornerRadius(20)
                VStack(spacing: 5) { Text("Kalan Kullanım Hakları:").font(.caption).foregroundColor(.gray); Text("1 Hafta Sonrası: 12 / 17").font(.subheadline).foregroundColor(.white); Text("1 Ay Sonrası: 5 / 8").font(.subheadline).foregroundColor(.white) }.padding(.top, 10)
            }
            Spacer()
            Button(action: { withAnimation { currentScreen = "history" } }) { HStack { Image(systemName: "clock.arrow.circlepath"); Text("Önceki Analizler"); Spacer(); Image(systemName: "chevron.right") }.font(.headline).padding().background(Color.white.opacity(0.1)).foregroundColor(.white).cornerRadius(15).padding(.horizontal, 30) }
            Spacer()
            Button(action: { userRole = "guest"; withAnimation { currentScreen = "welcome" } }) { HStack { Image(systemName: "rectangle.portrait.and.arrow.right"); Text("Hesaptan Çıkış Yap") }.font(.headline).foregroundColor(.red).padding().frame(maxWidth: .infinity).background(Color.red.opacity(0.1)).cornerRadius(15).padding(.horizontal, 30) }.padding(.bottom, 40)
        }.background(Color(red: 0.05, green: 0.05, blue: 0.1).edgesIgnoringSafeArea(.all))
    }
}

// MARK: - 7. Önceki Analizler (Geçmişte backend üzerinden yapılan tahminlerin tutulduğu geçmiş ekranı)
struct HistoryScreen: View {
    @Binding var currentScreen: String
    let pastAnalyses = [
        ("Bitcoin (BTC)", "24 Şubat 2026", "1 Hafta Sonrası", "$68,500 Tahmini"),
        ("Solana (SOL)", "21 Şubat 2026", "1 Ay Sonrası", "$145.20 Tahmini"),
        ("Ethereum (ETH)", "18 Şubat 2026", "1 Hafta Sonrası", "$3,300 Tahmini")
    ]
    var body: some View {
        VStack(alignment: .leading, spacing: 20) {
            HStack { Button(action: { withAnimation { currentScreen = "profile" } }) { HStack { Image(systemName: "chevron.left"); Text("Profil") }.foregroundColor(.gray) }; Spacer() }.padding(.top, 20).padding(.horizontal, 30)
            Text("Önceki Analizler").font(.largeTitle.bold()).foregroundColor(.white).padding(.horizontal, 30)
            ScrollView {
                VStack(spacing: 15) {
                    ForEach(pastAnalyses, id: \.0) { analysis in
                        VStack(alignment: .leading, spacing: 8) {
                            HStack { Text(analysis.0).font(.headline).foregroundColor(.white); Spacer(); Text(analysis.1).font(.caption).foregroundColor(.gray) }
                            Divider().background(Color.gray.opacity(0.3))
                            HStack { Text("Hedef:").font(.subheadline).foregroundColor(.gray); Text(analysis.2).font(.subheadline.bold()).foregroundColor(.blue); Spacer(); Text(analysis.3).font(.subheadline.bold()).foregroundColor(.green) }
                        }.padding().background(Color.white.opacity(0.05)).cornerRadius(15).padding(.horizontal, 30)
                    }
                }
            }
        }.background(Color(red: 0.05, green: 0.05, blue: 0.1).edgesIgnoringSafeArea(.all))
    }
}

// MARK: - 8. Yardımcı Görünümler ve Modeller (Arayüzde kullandığım alt komponentler ve JSON yapıları)
struct PlanCardView: View {
    let title: String; let price: String; let color: Color; let features: [String]
    var body: some View {
        VStack(alignment: .leading, spacing: 12) {
            HStack { Text(title).font(.title2.bold()).foregroundColor(color); Spacer(); Text(price).font(.headline).foregroundColor(.white) }
            Divider().background(Color.gray.opacity(0.3))
            ForEach(features, id: \.self) { feature in HStack(alignment: .top) { Image(systemName: "checkmark.circle.fill").foregroundColor(color).font(.footnote).padding(.top, 2); Text(feature).font(.footnote).foregroundColor(.gray) } }
            Button(action: { }) { Text("Seç").font(.subheadline.bold()).frame(maxWidth: .infinity).padding(.vertical, 10).background(color.opacity(0.2)).foregroundColor(color).cornerRadius(8).padding(.top, 5) }
        }.padding().background(Color.white.opacity(0.05)).cornerRadius(15).overlay(RoundedRectangle(cornerRadius: 15).stroke(color.opacity(0.3), lineWidth: 1)).padding(.horizontal)
    }
}

struct CoinRowView: View {
    let coin: CoinModel; let userRole: String
    var body: some View {
        HStack {
            Circle().frame(width: 45, height: 45).foregroundColor(Color.gray.opacity(0.3)).overlay(Text(coin.symbol.prefix(1)).bold().foregroundColor(.white))
            VStack(alignment: .leading, spacing: 4) { Text(coin.name).font(.headline).foregroundColor(.white); Text(coin.symbol).font(.caption).foregroundColor(.gray) }
            Spacer()
            VStack(alignment: .trailing, spacing: 4) {
                Text(coin.formattedPrice).font(.headline).foregroundColor(.white)
                HStack(spacing: 4) { Image(systemName: coin.isUp ? "arrowtriangle.up.fill" : "arrowtriangle.down.fill").font(.caption2); Text(coin.formattedChange).font(.subheadline) }.foregroundColor(coin.isUp ? .green : .red)
            }
        }.padding().background(Color(red: 0.1, green: 0.1, blue: 0.15)).cornerRadius(15).padding(.horizontal)
    }
}

struct CoinModel: Identifiable, Codable {
    var id = UUID(); let name: String; let symbol: String; let price: Double; let change: Double
    enum CodingKeys: String, CodingKey { case name, symbol, price, change }
    
    var formattedPrice: String {
        let formatter = NumberFormatter()
        formatter.numberStyle = .decimal
        formatter.maximumFractionDigits = 10
        formatter.minimumFractionDigits = 2
        formatter.decimalSeparator = "."
        formatter.groupingSeparator = ","
        return "$" + (formatter.string(from: NSNumber(value: price)) ?? "0.00")
    }
    var formattedChange: String { (change >= 0 ? "+" : "") + String(format: "%.2f%%", change) }
    var isUp: Bool { change >= 0 }
}

struct SearchResponse: Codable { let coins: [CoinSearchResult] }
struct CoinSearchResult: Identifiable, Codable { let id: String; let name: String; let symbol: String }

struct SearchResultRowView: View {
    let result: CoinSearchResult
    let action: () -> Void 
    var body: some View {
        HStack {
            Circle().frame(width: 45, height: 45).foregroundColor(Color.blue.opacity(0.3)).overlay(Text(result.symbol.prefix(1).uppercased()).bold().foregroundColor(.white))
            VStack(alignment: .leading, spacing: 4) { Text(result.name).font(.headline).foregroundColor(.white); Text(result.symbol.uppercased()).font(.caption).foregroundColor(.gray) }
            Spacer()
            Button(action: action) { Text("Analiz Et").font(.caption.bold()).padding(.horizontal, 14).padding(.vertical, 8).background(Color.green).foregroundColor(.black).cornerRadius(10) }
        }.padding().background(Color(red: 0.1, green: 0.1, blue: 0.15)).cornerRadius(15).padding(.horizontal)
    }
}