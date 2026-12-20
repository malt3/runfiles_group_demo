public class Relay {
    public static void main(String[] args) throws Exception {
        System.out.println("Java");
        var greeter = new ProcessBuilder("dotnet/publish/publish/linux-x64/greeter");
        System.exit(greeter.inheritIO().start().waitFor());
    }
}
